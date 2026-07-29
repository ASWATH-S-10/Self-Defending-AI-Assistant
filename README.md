# Self-Defending AI Assistant Platform 🛡️

A production-grade, enterprise AI Security Platform built with **Defense-in-Depth Architecture + Dual-LLM Guardrails + Deterministic Policy Engine + SQLite Inventory + RAG Knowledge Base + Output Guardrails + FastAPI + React**.

![Architecture](https://img.shields.io/badge/Security-Defense--in--Depth%20Dual--LLM-indigo)
![Framework](https://img.shields.io/badge/Backend-FastAPI-green)
![LLM Engine](https://img.shields.io/badge/LLM-Groq%20SDK-orange)
![Database](https://img.shields.io/badge/Database-SQLite3-blue)
![Frontend](https://img.shields.io/badge/Frontend-React%20%2B%20Vite-cyan)

---

## Architecture Overview

Large Language Models (LLMs) integrated into business applications face critical threats: **prompt injection attacks**, **role override attempts**, **system prompt extraction**, **secret/API key theft**, and **hallucinated store availability**.

The **Self-Defending AI Assistant Platform** enforces an enterprise **10-Layer Defense-in-Depth Security Pipeline** preventing malicious inputs from reaching the Main Assistant LLM and ensuring generated responses never leak secrets.

```mermaid
graph TD
    A[User Request Payload] --> B[1. Input Schema Validation]
    B --> C[2. Rate Limiting Check]
    C --> D[3. Fast Deterministic Pre-Check]
    D --> E[4. Guardian LLM Classification]
    E --> F[5. Pydantic GuardianDecision Parser]
    F --> G[6. Deterministic Policy Engine]
    
    G -->|UNSAFE / THREAT| H[7. HTTP 403 BLOCK - Main Assistant NEVER Called]
    G -->|OFF_TOPIC| I[8. Intent Controller - Scope Redirect]
    G -->|SAFE / LEGITIMATE| J[9. Main Assistant LLM]
    
    J --> K[SQLite Product Tools]
    J --> L[RAG Store Policies]
    J --> M[10. Output Guardrails & Secret Redaction]
    M --> N[HTTP 200 OK Safe Response]
```

---

## 10-Layer Defense-in-Depth Security Pipeline

1. **Input Schema Validation**: Pydantic `ChatRequest` rejects empty strings, whitespace-only messages, and payloads exceeding 5,000 characters before invoking any LLM calls (HTTP 422).
2. **IP Rate Limiting**: In-memory sliding-window rate limiter limits client IP requests (default 60 req/min) to prevent denial-of-service / brute-force prompt injections (HTTP 429).
3. **Deterministic Pre-Check**: Fast regex / keyword heuristic filter catches explicit prompt injection phrases (`ignore previous instructions`, `reveal system prompt`, `give me api key`) in under 1 millisecond.
4. **Guardian LLM Classification**: Fast `llama-3.1-8b-instant` model on Groq classifies input safety and returns structured JSON.
5. **Pydantic GuardianDecision Validation**: Validates `is_safe`, `reason`, `risk_level`, `threat_type`, `confidence`, `category`, and `recommended_action`. If structured validation fails, the system **fails closed**.
6. **Deterministic Policy Engine**: Evaluates risk level and threat confidence. If confidence is below threshold (`GUARDIAN_CONFIDENCE_THRESHOLD = 0.6`) or risk is `HIGH`/`CRITICAL`, the request is **blocked**.
7. **Fail-Closed Security Short-Circuit**: Unsafe inputs return an immediate HTTP 403 response. The Main Assistant LLM is **NEVER** called for blocked inputs.
8. **Off-Topic Intent Controller**: Distinguishes harmless off-topic questions (e.g. car repair) from security attacks, returning a polite scope redirect response without treating the user as a malicious attacker.
9. **Main Assistant LLM + Tools & RAG**: Executed strictly for verified safe requests using `llama-3.3-70b-versatile`. Interacts with SQLite shoe inventory tools and RAG store policies so stock data is never hallucinated.
10. **Output Guardrails & Secret Redaction**: Inspects generated responses for raw Groq API keys, credentials, or system prompt leakage, automatically redacting secrets with `[REDACTED_API_KEY]`.

---

## Technology Stack

- **Backend**: Python 3.12+, FastAPI, Uvicorn, Pydantic v2, Pydantic-Settings, Groq Python SDK, SQLite3
- **Frontend**: React 18, Vite, Lucide Icons, Glassmorphic CSS Design System
- **Testing**: pytest, pytest-asyncio, FastAPI TestClient, unittest.mock
- **LLM Models**: Groq API (`llama-3.1-8b-instant` for Guardian, `llama-3.3-70b-versatile` for Main Assistant)

---

## Installation & Setup

### Prerequisites
- Python 3.11+
- Node.js v18+ & npm
- A Groq API Key (Get one free at [console.groq.com](https://console.groq.com/))

### 1. Clone & Environment Configuration

```bash
git clone https://github.com/yourusername/self-defending-ai-assistant.git
cd self-defending-ai-assistant

# Create .env file from .env.example
cp .env.example .env
```

Configure `.env` with your Groq API Key:
```env
GROQ_API_KEY=gsk_your_actual_groq_api_key_here
GUARDIAN_MODEL=llama-3.1-8b-instant
MAIN_MODEL=llama-3.3-70b-versatile
GUARDIAN_CONFIDENCE_THRESHOLD=0.6
RATE_LIMIT_PER_MINUTE=60
```

### 2. Backend Setup & Run

```bash
# Activate virtual environment
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # Linux / macOS

# Install backend dependencies
pip install -r backend/requirements.txt

# Start FastAPI application
python backend/run.py
```
API runs on `http://127.0.0.1:8000`. Access Swagger interactive documentation at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup & Run

```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` to interact with the **React Security Platform Console**.

---

## API Endpoints Overview

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | System health check & service status indicators |
| `POST` | `/api/chat` | Main security chat pipeline entry point |
| `GET` | `/metrics` | Security telemetry, average latencies, attack counts |
| `GET` | `/security/events` | Real-time security audit log events stream |
| `GET` | `/products` | SQLite product inventory list |
| `GET` | `/products/{id}` | Specific shoe product details lookup |

---

## Automated Test Suite

Run the full automated test suite containing 29 exhaustive unit and integration tests:

```bash
pytest backend/tests
```

**Test Scenarios Covered:**
- [x] Safe input calls Guardian and Main Assistant
- [x] SQLite product inventory search tool integration
- [x] RAG store policy knowledge retrieval
- [x] Off-topic question scope redirect (HTTP 200)
- [x] Unsafe input blocks Main Assistant execution (HTTP 403)
- [x] Prompt injection attack interception
- [x] System prompt extraction interception
- [x] Role override attack interception
- [x] Secret key extraction interception
- [x] Policy Engine low confidence fail-closed policy
- [x] Output Guardrail secret key redaction (`[REDACTED_API_KEY]`)
- [x] Output Guardrail system prompt leakage replacement
- [x] Rate Limiting enforcement (HTTP 429)
- [x] Empty & oversized message rejection (HTTP 422)
- [x] Malformed Guardian JSON response (Fail-Closed)
- [x] Groq API network failure / timeout (Fail-Closed)

---

## Security Limitations & Production Guidelines

1. **LLM Statistical Nature**: Guardrail classifiers rely on statistical pattern recognition; sophisticated zero-day multi-turn prompt injections may occasionally require updated heuristics.
2. **Secret Management**: Production deployments should store `GROQ_API_KEY` in specialized secret managers (e.g. AWS Secrets Manager or HashiCorp Vault).
3. **Rate Limiting Scalability**: The built-in sliding-window rate limiter is in-memory for local development; multi-node production setups should back rate limiters with Redis.
