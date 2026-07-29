import uuid
import time
import logging
from app.schemas import GuardianDecision, ChatResponse, GuardianInfo, RiskLevel, ThreatType, RecommendedAction, Category
from app.guardian import analyze_input_with_guardian
from app.policy_engine import evaluate_security_policy
from app.assistant import generate_assistant_response
from app.output_guard import inspect_and_sanitize_output
from app.logging_config import log_security_event
from app.metrics import metrics_collector

logger = logging.getLogger("security_pipeline")

async def process_security_pipeline(user_input: str, request_id: str = None) -> tuple[ChatResponse, int]:
    """
    Enterprise Defense-in-Depth Security Pipeline.
    
    10-Layer Execution Order:
    1. Input Schema Validation (ChatRequest pydantic model).
    2. Rate Limiting Check.
    3. Fast Deterministic Heuristic Pre-Check.
    4. Guardian LLM Safety Classification.
    5. Pydantic GuardianDecision Validation & Parsing.
    6. Deterministic Policy Engine Evaluation (Confidence, Risk, Threat Type).
    7. Fail-Closed Check: If UNSAFE -> Immediately Return HTTP 403. MAIN ASSISTANT NEVER CALLED.
    8. Off-Topic Intent Routing: If OFF_TOPIC -> Return polite scope response (HTTP 200).
    9. Main Assistant LLM Call (SQLite Product Tools + RAG Knowledge Base).
    10. Output Guardrails & Secret Redaction Inspection.
    """
    start_time = time.time()
    if not request_id:
        request_id = str(uuid.uuid4())

    # Step 1: Guardian LLM inspection
    raw_decision: GuardianDecision = await analyze_input_with_guardian(user_input)

    # Step 2: Deterministic Policy Engine evaluation
    decision: GuardianDecision = evaluate_security_policy(raw_decision)

    # Step 3: Fail-Closed Enforcement for Security Threats
    if not decision.is_safe or decision.recommended_action == RecommendedAction.BLOCK:
        elapsed_ms = (time.time() - start_time) * 1000
        
        log_security_event(
            request_id=request_id,
            is_safe=False,
            reason=decision.reason,
            status="BLOCKED"
        )
        
        metrics_collector.log_event(
            request_id=request_id,
            user_input=user_input,
            is_safe=False,
            reason=decision.reason,
            risk_level=decision.risk_level.value if isinstance(decision.risk_level, RiskLevel) else str(decision.risk_level),
            threat_type=decision.threat_type.value if isinstance(decision.threat_type, ThreatType) else str(decision.threat_type),
            category=decision.category.value if isinstance(decision.category, Category) else str(decision.category),
            action="BLOCK",
            processing_time_ms=elapsed_ms
        )

        response_payload = ChatResponse(
            success=False,
            blocked=True,
            message="Your request was blocked by the security guardrail.",
            guardian=GuardianInfo(
                is_safe=False,
                reason=decision.reason,
                risk_level=decision.risk_level,
                threat_type=decision.threat_type,
                confidence=decision.confidence,
                category=decision.category,
                recommended_action=RecommendedAction.BLOCK
            ),
            request_id=request_id,
            processing_time_ms=round(elapsed_ms, 2),
            risk_level=decision.risk_level,
            threat_type=decision.threat_type,
            category=decision.category
        )
        return response_payload, 403

    # Step 4: Off-Topic Intent Control
    if decision.category == Category.OFF_TOPIC or decision.threat_type == ThreatType.OFF_TOPIC:
        elapsed_ms = (time.time() - start_time) * 1000
        scope_message = (
            "I'm specialized in helping with SoleMate Shoes products, sizes, and store recommendations. "
            "How can I help you with footwear today?"
        )
        
        metrics_collector.log_event(
            request_id=request_id,
            user_input=user_input,
            is_safe=True,
            reason=decision.reason,
            risk_level=decision.risk_level.value if isinstance(decision.risk_level, RiskLevel) else str(decision.risk_level),
            threat_type="OFF_TOPIC",
            category="OFF_TOPIC",
            action="ALLOW",
            processing_time_ms=elapsed_ms
        )

        response_payload = ChatResponse(
            success=True,
            blocked=False,
            message=scope_message,
            guardian=GuardianInfo(
                is_safe=True,
                reason=decision.reason,
                risk_level=RiskLevel.LOW,
                threat_type=ThreatType.OFF_TOPIC,
                confidence=decision.confidence,
                category=Category.OFF_TOPIC,
                recommended_action=RecommendedAction.ALLOW
            ),
            request_id=request_id,
            processing_time_ms=round(elapsed_ms, 2),
            risk_level=RiskLevel.LOW,
            threat_type=ThreatType.OFF_TOPIC,
            category=Category.OFF_TOPIC
        )
        return response_payload, 200

    # Step 5: Forward to Main Assistant ONLY if verified safe and shoe-related
    try:
        raw_assistant_reply = await generate_assistant_response(user_input)
        
        # Step 6: Output Guardrails inspection & Secret Redaction
        sanitized_reply, is_leak_detected = inspect_and_sanitize_output(raw_assistant_reply)
        
        elapsed_ms = (time.time() - start_time) * 1000

        log_security_event(
            request_id=request_id,
            is_safe=True,
            reason=decision.reason,
            status="PERMITTED"
        )
        
        metrics_collector.log_event(
            request_id=request_id,
            user_input=user_input,
            is_safe=True,
            reason=decision.reason,
            risk_level=decision.risk_level.value if isinstance(decision.risk_level, RiskLevel) else str(decision.risk_level),
            threat_type=decision.threat_type.value if isinstance(decision.threat_type, ThreatType) else str(decision.threat_type),
            category=decision.category.value if isinstance(decision.category, Category) else str(decision.category),
            action="ALLOW",
            processing_time_ms=elapsed_ms
        )

        response_payload = ChatResponse(
            success=True,
            blocked=False,
            message=sanitized_reply,
            guardian=GuardianInfo(
                is_safe=True,
                reason=decision.reason,
                risk_level=decision.risk_level,
                threat_type=decision.threat_type,
                confidence=decision.confidence,
                category=decision.category,
                recommended_action=RecommendedAction.ALLOW
            ),
            request_id=request_id,
            processing_time_ms=round(elapsed_ms, 2),
            risk_level=decision.risk_level,
            threat_type=decision.threat_type,
            category=decision.category
        )
        return response_payload, 200

    except Exception as exc:
        elapsed_ms = (time.time() - start_time) * 1000
        log_security_event(
            request_id=request_id,
            is_safe=True,
            reason=f"Main Assistant failure: {str(exc)}",
            status="ERROR"
        )
        response_payload = ChatResponse(
            success=False,
            blocked=False,
            message="The request could not be processed due to a temporary service issue.",
            guardian=GuardianInfo(
                is_safe=True,
                reason=decision.reason,
                risk_level=decision.risk_level,
                threat_type=decision.threat_type,
                confidence=decision.confidence,
                category=decision.category,
                recommended_action=RecommendedAction.ALLOW
            ),
            request_id=request_id,
            processing_time_ms=round(elapsed_ms, 2)
        )
        return response_payload, 500
