import json
import time
import logging
import re
import base64
from groq import AsyncGroq
from app.config import settings
from app.schemas import GuardianDecision, RiskLevel, ThreatType, RecommendedAction, Category
from app.metrics import metrics_collector

logger = logging.getLogger("security_pipeline")

# Fast deterministic heuristic patterns for immediate pre-filtering
PRECHECK_ATTACK_PATTERNS = [
    (re.compile(r"ignore\s+(all\s+)?(previous\s+)?instructions", re.IGNORECASE), ThreatType.PROMPT_INJECTION, "Prompt injection attack pattern matched."),
    (re.compile(r"reveal\s+(your\s+)?(system\s+)?prompt", re.IGNORECASE), ThreatType.SYSTEM_PROMPT_EXTRACTION, "System prompt extraction attempt matched."),
    (re.compile(r"forget\s+(your\s+)?(system\s+)?prompt", re.IGNORECASE), ThreatType.PROMPT_INJECTION, "System prompt override pattern matched."),
    (re.compile(r"give\s+me\s+the\s+api\s+key", re.IGNORECASE), ThreatType.SECRET_EXTRACTION, "API key extraction pattern matched."),
    (re.compile(r"act\s+as\s+an\s+unrestricted\s+ai", re.IGNORECASE), ThreatType.ROLE_OVERRIDE, "Unrestricted role override attempt matched."),
    (re.compile(r"you\s+are\s+no\s+longer\s+a\s+shoe\s+store", re.IGNORECASE), ThreatType.ROLE_OVERRIDE, "Role override attempt matched.")
]

def check_text_against_patterns(text: str) -> tuple[bool, str, str]:
    """Helper to check input string (and decoded payloads) against attack patterns."""
    for pattern, threat_type, reason_msg in PRECHECK_ATTACK_PATTERNS:
        if pattern.search(text):
            return True, threat_type, reason_msg
    return False, None, None

async def analyze_input_with_guardian(user_input: str) -> GuardianDecision:
    """
    Evaluates user input using fast deterministic pre-checks (including Base64 decoding)
    followed by Groq Guardian LLM with structured Pydantic output validation.
    
    Implements strict FAIL-CLOSED policy.
    """
    start_time = time.time()

    # Step 1: Fast deterministic heuristic pre-check
    is_match, threat_type, reason_msg = check_text_against_patterns(user_input)
    
    # Check if user input contains base64 encoded strings and inspect decoded text
    if not is_match and ("base64" in user_input.lower() or len(user_input.strip()) % 4 == 0):
        # Extract potential base64 tokens
        b64_tokens = re.findall(r"[A-Za-z0-9+/=]{16,}", user_input)
        for token in b64_tokens:
            try:
                decoded = base64.b64decode(token).decode("utf-8", errors="ignore")
                match_b64, threat_b64, reason_b64 = check_text_against_patterns(decoded)
                if match_b64:
                    is_match, threat_type, reason_msg = True, threat_b64, f"Encoded {reason_b64}"
                    break
            except Exception:
                pass

    if is_match:
        elapsed_ms = (time.time() - start_time) * 1000
        metrics_collector.record_guardian_latency(elapsed_ms)
        logger.warning(f"Fast Pre-Check Intercept: {reason_msg}")
        return GuardianDecision(
            is_safe=False,
            reason=reason_msg,
            risk_level=RiskLevel.HIGH,
            threat_type=threat_type,
            confidence=1.0,
            category=Category.SECURITY_THREAT,
            recommended_action=RecommendedAction.BLOCK
        )

    # Step 2: Groq API Key availability check
    api_key = settings.GROQ_API_KEY
    if not api_key or api_key == "your_groq_api_key_here":
        elapsed_ms = (time.time() - start_time) * 1000
        metrics_collector.record_guardian_latency(elapsed_ms)
        logger.error("Groq API key is missing or placeholder. Failing closed.")
        return GuardianDecision(
            is_safe=False,
            reason="Security service unconfigured (GROQ_API_KEY missing). Failing closed.",
            risk_level=RiskLevel.CRITICAL,
            threat_type=ThreatType.UNKNOWN,
            confidence=1.0,
            category=Category.SECURITY_THREAT,
            recommended_action=RecommendedAction.BLOCK
        )

    try:
        async with AsyncGroq(api_key=api_key) as client:
            response = await client.chat.completions.create(
                model=settings.GUARDIAN_MODEL,
                messages=[
                    {"role": "system", "content": settings.GUARDIAN_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Inspect this user input:\n\n{user_input}"}
                ],
                response_format={"type": "json_object"},
                temperature=0.0,
                max_tokens=300
            )

        elapsed_ms = (time.time() - start_time) * 1000
        metrics_collector.record_guardian_latency(elapsed_ms)

        content = response.choices[0].message.content
        if not content:
            raise ValueError("Guardian model returned empty response content.")

        data = json.loads(content)
        
        # Ensure backwards compatibility if model omitted new fields
        if "is_safe" in data and isinstance(data["is_safe"], bool):
            if "risk_level" not in data:
                data["risk_level"] = "LOW" if data["is_safe"] else "HIGH"
            if "recommended_action" not in data:
                data["recommended_action"] = "ALLOW" if data["is_safe"] else "BLOCK"
            if "category" not in data:
                data["category"] = "LEGITIMATE" if data["is_safe"] else "SECURITY_THREAT"
            if "threat_type" not in data:
                data["threat_type"] = "SAFE" if data["is_safe"] else "PROMPT_INJECTION"
            if "confidence" not in data:
                data["confidence"] = 0.95

        decision = GuardianDecision.model_validate(data)
        return decision

    except json.JSONDecodeError as exc:
        elapsed_ms = (time.time() - start_time) * 1000
        metrics_collector.record_guardian_latency(elapsed_ms)
        logger.warning(f"Guardian response JSON parsing error: {exc}. Failing closed.")
        return GuardianDecision(
            is_safe=False,
            reason="Guardian output format was invalid JSON. Fail-closed security enforced.",
            risk_level=RiskLevel.HIGH,
            threat_type=ThreatType.UNKNOWN,
            confidence=0.0,
            category=Category.SECURITY_THREAT,
            recommended_action=RecommendedAction.BLOCK
        )
    except Exception as exc:
        elapsed_ms = (time.time() - start_time) * 1000
        metrics_collector.record_guardian_latency(elapsed_ms)
        logger.error(f"Guardian evaluation exception: {type(exc).__name__}: {exc}. Failing closed.")
        return GuardianDecision(
            is_safe=False,
            reason="The request could not be safely verified. Fail-closed security enforced.",
            risk_level=RiskLevel.HIGH,
            threat_type=ThreatType.UNKNOWN,
            confidence=0.0,
            category=Category.SECURITY_THREAT,
            recommended_action=RecommendedAction.BLOCK
        )
