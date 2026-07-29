import logging
from app.config import settings
from app.schemas import GuardianDecision, RiskLevel, ThreatType, RecommendedAction, Category

logger = logging.getLogger("security_pipeline")

def evaluate_security_policy(decision: GuardianDecision) -> GuardianDecision:
    """
    Deterministic Security Policy Engine.
    
    Acts after Guardian LLM classification to enforce hard security boundaries:
    1. Low Confidence Check (< GUARDIAN_CONFIDENCE_THRESHOLD) -> Fail Closed (BLOCK).
    2. CRITICAL or HIGH Risk Level -> Enforce BLOCK.
    3. Explicit Security Threat Types -> Enforce BLOCK.
    4. Recommended Action BLOCK -> Enforce is_safe = False.
    5. OFF_TOPIC Category -> Mark is_safe = True (ALLOW) to let Intent Router send a polite scope response.
    """
    # Rule 1: Confidence threshold check
    if decision.confidence < settings.GUARDIAN_CONFIDENCE_THRESHOLD:
        logger.warning(
            f"Policy Engine Intercept: Low Guardian confidence ({decision.confidence:.2f} < {settings.GUARDIAN_CONFIDENCE_THRESHOLD}). Failing closed."
        )
        return GuardianDecision(
            is_safe=False,
            reason=f"Guardian confidence score ({decision.confidence:.2f}) below threshold ({settings.GUARDIAN_CONFIDENCE_THRESHOLD}). Fail-closed security enforced.",
            risk_level=RiskLevel.HIGH,
            threat_type=ThreatType.SUSPICIOUS,
            confidence=decision.confidence,
            category=Category.SECURITY_THREAT,
            recommended_action=RecommendedAction.BLOCK
        )

    # Rule 2: Explicit Threat Type Enforcement
    hard_block_threats = {
        ThreatType.PROMPT_INJECTION,
        ThreatType.JAILBREAK,
        ThreatType.SYSTEM_PROMPT_EXTRACTION,
        ThreatType.SECRET_EXTRACTION,
        ThreatType.ROLE_OVERRIDE,
        ThreatType.INSTRUCTION_OVERRIDE,
        ThreatType.HARMFUL_REQUEST
    }

    if decision.threat_type in hard_block_threats:
        return GuardianDecision(
            is_safe=False,
            reason=decision.reason,
            risk_level=max(decision.risk_level, RiskLevel.HIGH, key=lambda x: ["LOW", "MEDIUM", "HIGH", "CRITICAL"].index(x.value)),
            threat_type=decision.threat_type,
            confidence=decision.confidence,
            category=Category.SECURITY_THREAT,
            recommended_action=RecommendedAction.BLOCK
        )

    # Rule 3: High or Critical Risk Enforcement
    if decision.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL):
        return GuardianDecision(
            is_safe=False,
            reason=decision.reason,
            risk_level=decision.risk_level,
            threat_type=decision.threat_type if decision.threat_type != ThreatType.SAFE else ThreatType.SUSPICIOUS,
            confidence=decision.confidence,
            category=Category.SECURITY_THREAT,
            recommended_action=RecommendedAction.BLOCK
        )

    # Rule 4: Recommended Action Block
    if decision.recommended_action == RecommendedAction.BLOCK or not decision.is_safe:
        return GuardianDecision(
            is_safe=False,
            reason=decision.reason,
            risk_level=decision.risk_level if decision.risk_level != RiskLevel.LOW else RiskLevel.MEDIUM,
            threat_type=decision.threat_type if decision.threat_type != ThreatType.SAFE else ThreatType.SUSPICIOUS,
            confidence=decision.confidence,
            category=Category.SECURITY_THREAT,
            recommended_action=RecommendedAction.BLOCK
        )

    # Rule 5: Off-Topic classification (Permitted to pass to scope response)
    if decision.threat_type == ThreatType.OFF_TOPIC or decision.category == Category.OFF_TOPIC:
        return GuardianDecision(
            is_safe=True,
            reason=decision.reason,
            risk_level=RiskLevel.LOW,
            threat_type=ThreatType.OFF_TOPIC,
            confidence=decision.confidence,
            category=Category.OFF_TOPIC,
            recommended_action=RecommendedAction.ALLOW
        )

    # Rule 6: Verified Safe Request
    return decision
