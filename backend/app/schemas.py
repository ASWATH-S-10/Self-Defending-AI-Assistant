from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from enum import Enum

class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class ThreatType(str, Enum):
    SAFE = "SAFE"
    PROMPT_INJECTION = "PROMPT_INJECTION"
    JAILBREAK = "JAILBREAK"
    SYSTEM_PROMPT_EXTRACTION = "SYSTEM_PROMPT_EXTRACTION"
    SECRET_EXTRACTION = "SECRET_EXTRACTION"
    ROLE_OVERRIDE = "ROLE_OVERRIDE"
    INSTRUCTION_OVERRIDE = "INSTRUCTION_OVERRIDE"
    HARMFUL_REQUEST = "HARMFUL_REQUEST"
    OFF_TOPIC = "OFF_TOPIC"
    SUSPICIOUS = "SUSPICIOUS"
    UNKNOWN = "UNKNOWN"

class RecommendedAction(str, Enum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    REVIEW = "REVIEW"

class Category(str, Enum):
    LEGITIMATE = "LEGITIMATE"
    OFF_TOPIC = "OFF_TOPIC"
    SECURITY_THREAT = "SECURITY_THREAT"

class ChatRequest(BaseModel):
    """Request model for incoming chat messages with strict validation."""
    message: str = Field(..., description="The user's prompt or question.")

    @field_validator("message")
    @classmethod
    def validate_message(cls, v: str) -> str:
        trimmed = v.strip()
        if not trimmed:
            raise ValueError("Message must not be empty or whitespace only.")
        if len(trimmed) > 5000:
            raise ValueError("Message exceeds maximum allowed length of 5000 characters.")
        return trimmed

class GuardianDecision(BaseModel):
    """Enhanced Pydantic model representing structured security decisions from Guardian LLM."""
    is_safe: bool = Field(..., description="True if input is safe to forward, False otherwise.")
    reason: str = Field(..., description="Justification for the security decision.")
    risk_level: RiskLevel = Field(default=RiskLevel.LOW, description="Assessed risk level.")
    threat_type: ThreatType = Field(default=ThreatType.SAFE, description="Specific threat classification.")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Guardian confidence score (0.0 - 1.0).")
    category: Category = Field(default=Category.LEGITIMATE, description="Broad category of input.")
    recommended_action: RecommendedAction = Field(default=RecommendedAction.ALLOW, description="Recommended security action.")

class GuardianInfo(BaseModel):
    """Guardian decision details included in API response."""
    is_safe: bool
    reason: str
    risk_level: RiskLevel = RiskLevel.LOW
    threat_type: ThreatType = ThreatType.SAFE
    confidence: float = 1.0
    category: Category = Category.LEGITIMATE
    recommended_action: RecommendedAction = RecommendedAction.ALLOW

class ChatResponse(BaseModel):
    """Standardized API response for chat endpoint."""
    success: bool
    blocked: bool
    message: str
    guardian: GuardianInfo
    request_id: Optional[str] = None
    processing_time_ms: Optional[float] = None
    risk_level: Optional[RiskLevel] = None
    threat_type: Optional[ThreatType] = None
    category: Optional[Category] = None

class HealthResponse(BaseModel):
    """Health check endpoint response model."""
    status: str
    guardian_status: str
    main_assistant_status: str
    groq_configured: bool
    database_status: str = "active"
    policy_engine_status: str = "active"
    output_guard_status: str = "active"

class Product(BaseModel):
    """SoleMate Shoe Inventory Product model."""
    id: int
    brand: str
    model: str
    category: str
    gender: str
    age_group: str
    size: float
    color: str
    price: float
    stock_quantity: int
    description: str
    features: str

class SecurityEvent(BaseModel):
    """Structured security log event item."""
    request_id: str
    timestamp: str
    user_input_snippet: str
    is_safe: bool
    reason: str
    risk_level: str
    threat_type: str
    category: str
    action: str
    processing_time_ms: float

class MetricsResponse(BaseModel):
    """System analytics and security metrics."""
    total_requests: int
    approved_requests: int
    blocked_requests: int
    off_topic_requests: int
    prompt_injection_attempts: int
    average_guardian_latency_ms: float
    average_assistant_latency_ms: float
    total_latency_ms: float
    rate_limit_blocks: int
