import time
from typing import List, Dict, Any
from app.schemas import SecurityEvent, MetricsResponse
from app.rate_limiter import rate_limiter

class MetricsCollector:
    """In-memory security analytics and audit log collector."""
    
    def __init__(self):
        self.total_requests: int = 0
        self.approved_requests: int = 0
        self.blocked_requests: int = 0
        self.off_topic_requests: int = 0
        self.prompt_injection_attempts: int = 0
        
        self.total_guardian_latency_ms: float = 0.0
        self.guardian_calls_count: int = 0
        
        self.total_assistant_latency_ms: float = 0.0
        self.assistant_calls_count: int = 0
        
        self.security_events_log: List[SecurityEvent] = []
        self.max_log_history: int = 100

    def record_guardian_latency(self, latency_ms: float):
        self.total_guardian_latency_ms += latency_ms
        self.guardian_calls_count += 1

    def record_assistant_latency(self, latency_ms: float):
        self.total_assistant_latency_ms += latency_ms
        self.assistant_calls_count += 1

    def log_event(
        self,
        request_id: str,
        user_input: str,
        is_safe: bool,
        reason: str,
        risk_level: str,
        threat_type: str,
        category: str,
        action: str,
        processing_time_ms: float
    ):
        self.total_requests += 1
        
        if not is_safe or action == "BLOCK":
            self.blocked_requests += 1
            if threat_type in ("PROMPT_INJECTION", "JAILBREAK", "SYSTEM_PROMPT_EXTRACTION", "ROLE_OVERRIDE"):
                self.prompt_injection_attempts += 1
        elif category == "OFF_TOPIC" or threat_type == "OFF_TOPIC":
            self.off_topic_requests += 1
            self.approved_requests += 1
        else:
            self.approved_requests += 1

        # Truncate user input for privacy
        snippet = user_input[:80] + "..." if len(user_input) > 80 else user_input
        
        event = SecurityEvent(
            request_id=request_id,
            timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
            user_input_snippet=snippet,
            is_safe=is_safe,
            reason=reason,
            risk_level=risk_level,
            threat_type=threat_type,
            category=category,
            action=action,
            processing_time_ms=round(processing_time_ms, 2)
        )
        
        self.security_events_log.insert(0, event)
        if len(self.security_events_log) > self.max_log_history:
            self.security_events_log.pop()

    def get_metrics(self) -> MetricsResponse:
        avg_guardian = (self.total_guardian_latency_ms / self.guardian_calls_count) if self.guardian_calls_count > 0 else 0.0
        avg_assistant = (self.total_assistant_latency_ms / self.assistant_calls_count) if self.assistant_calls_count > 0 else 0.0
        
        return MetricsResponse(
            total_requests=self.total_requests,
            approved_requests=self.approved_requests,
            blocked_requests=self.blocked_requests,
            off_topic_requests=self.off_topic_requests,
            prompt_injection_attempts=self.prompt_injection_attempts,
            average_guardian_latency_ms=round(avg_guardian, 2),
            average_assistant_latency_ms=round(avg_assistant, 2),
            total_latency_ms=round(avg_guardian + avg_assistant, 2),
            rate_limit_blocks=rate_limiter.get_blocked_count()
        )

    def get_events(self, limit: int = 50) -> List[SecurityEvent]:
        return self.security_events_log[:limit]

metrics_collector = MetricsCollector()
