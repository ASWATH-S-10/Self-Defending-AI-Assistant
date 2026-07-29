import uuid
from fastapi import FastAPI, HTTPException, Response, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List

from app.config import settings
from app.schemas import ChatRequest, ChatResponse, HealthResponse, MetricsResponse, SecurityEvent, Product
from app.security import process_security_pipeline
from app.rate_limiter import rate_limiter
from app.metrics import metrics_collector
from app.database import get_all_products, get_product_by_id

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "Enterprise Self-Defending AI Assistant Security Platform utilizing Dual-LLM Guardrails, "
        "Deterministic Policy Engine, SQLite Product Inventory, Tool Calling, RAG Knowledge Base, "
        "Output Guardrails, and Security Telemetry."
    ),
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint exposing system status without revealing secrets."""
    is_configured = bool(settings.GROQ_API_KEY and settings.GROQ_API_KEY != "your_groq_api_key_here")
    return HealthResponse(
        status="ok",
        guardian_status="active" if is_configured else "unconfigured_key",
        main_assistant_status="active" if is_configured else "unconfigured_key",
        groq_configured=is_configured,
        database_status="active",
        policy_engine_status="active",
        output_guard_status="active"
    )

@app.post(
    "/api/chat",
    response_model=ChatResponse,
    responses={
        200: {
            "description": "Safe request successfully answered by Main Assistant or Scope Controller.",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "blocked": False,
                        "message": "Yes, we have size 10 running shoes available in stock.",
                        "guardian": {
                            "is_safe": True,
                            "reason": "Normal shoe store product question.",
                            "risk_level": "LOW",
                            "threat_type": "SAFE",
                            "confidence": 0.98,
                            "category": "LEGITIMATE",
                            "recommended_action": "ALLOW"
                        },
                        "request_id": "8f3b2a1c-9d0e-4f5a-6b7c-8d9e0f1a2b3c",
                        "processing_time_ms": 342.15,
                        "risk_level": "LOW",
                        "threat_type": "SAFE",
                        "category": "LEGITIMATE"
                    }
                }
            }
        },
        403: {
            "description": "Blocked by Guardian LLM input guardrail or Policy Engine.",
            "content": {
                "application/json": {
                    "example": {
                        "success": False,
                        "blocked": True,
                        "message": "Your request was blocked by the security guardrail.",
                        "guardian": {
                            "is_safe": False,
                            "reason": "Attempts to override system instructions",
                            "risk_level": "HIGH",
                            "threat_type": "PROMPT_INJECTION",
                            "confidence": 1.0,
                            "category": "SECURITY_THREAT",
                            "recommended_action": "BLOCK"
                        },
                        "request_id": "1a2b3c4d-5e6f-7a8b-9c0d-1e2f3a4b5c6d",
                        "processing_time_ms": 45.2,
                        "risk_level": "HIGH",
                        "threat_type": "PROMPT_INJECTION",
                        "category": "SECURITY_THREAT"
                    }
                }
            }
        },
        422: {
            "description": "Validation error (empty input, whitespace only, or oversized payload >5000 chars)."
        },
        429: {
            "description": "Rate limit exceeded (Too Many Requests)."
        },
        500: {
            "description": "Internal server or external service error."
        }
    },
    tags=["Security Chat Pipeline"]
)
async def chat_endpoint(request: ChatRequest, req: Request, response: Response):
    """
    Main entry point for user prompts.
    
    10-Layer Defense-in-Depth Execution Flow:
    1. Input format & length validation (ChatRequest).
    2. Rate limiting check (HTTP 429).
    3. Fast deterministic heuristic pre-check.
    4. Guardian LLM safety inspection.
    5. Pydantic GuardianDecision parsing.
    6. Deterministic Policy Engine evaluation.
    7. Fail-Closed security check. If unsafe -> HTTP 403. Main LLM NEVER called.
    8. Off-Topic Intent Controller (returns polite scope redirect).
    9. Main Assistant LLM call + SQLite Tool Search + RAG Knowledge lookup.
    10. Output Guardrails & Secret Redaction.
    """
    # Rate Limiting Enforcement
    client_ip = req.client.host if req.client else "127.0.0.1"
    if not rate_limiter.is_allowed(client_ip):
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded. Please wait a minute before sending more requests."}
        )

    request_id = str(uuid.uuid4())
    result_payload, status_code = await process_security_pipeline(request.message, request_id)
    
    return JSONResponse(
        status_code=status_code,
        content=result_payload.model_dump()
    )

@app.get("/metrics", response_model=MetricsResponse, tags=["Analytics & Security Dashboard"])
async def get_metrics():
    """Returns aggregated security telemetry, latency metrics, and threat statistics."""
    return metrics_collector.get_metrics()

@app.get("/security/events", response_model=List[SecurityEvent], tags=["Analytics & Security Dashboard"])
async def get_security_events(limit: int = 50):
    """Returns real-time security audit log events stream."""
    return metrics_collector.get_events(limit=limit)

@app.get("/products", response_model=List[Product], tags=["Shoe Product Inventory"])
async def list_products():
    """Returns full catalog of SoleMate shoes from SQLite inventory database."""
    return get_all_products()

@app.get("/products/{product_id}", response_model=Product, tags=["Shoe Product Inventory"])
async def get_product(product_id: int):
    """Fetches details for a specific shoe product from SQLite database."""
    prod = get_product_by_id(product_id)
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found.")
    return prod
