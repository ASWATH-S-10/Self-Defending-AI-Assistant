import time
import logging
from groq import AsyncGroq
from app.config import settings
from app.tools import execute_product_search
from app.knowledge_base import retrieve_store_knowledge
from app.metrics import metrics_collector

logger = logging.getLogger("security_pipeline")

async def generate_assistant_response(approved_input: str) -> str:
    """
    Main Assistant customer support service for SoleMate Shoes.
    Executes ONLY after Guardian LLM & Policy Engine explicitly approve user input.
    Integrates SQLite Product Inventory Tool and RAG Knowledge Base.
    """
    start_time = time.time()
    api_key = settings.GROQ_API_KEY
    if not api_key or api_key == "your_groq_api_key_here":
        raise ValueError("GROQ_API_KEY is missing or invalid.")

    # Context enrichment buffers
    inventory_context = ""
    rag_context = ""

    # Check 1: Tool invocation for inventory / shoe product search
    if any(kw in approved_input.lower() for kw in ["shoe", "shoes", "size", "running", "walking", "stock", "have", "available", "price", "buy", "recommend"]):
        inventory_context = execute_product_search(query=approved_input)

    # Check 2: RAG Knowledge Base lookup for store policies
    kb_result = retrieve_store_knowledge(approved_input)
    if kb_result:
        rag_context = kb_result

    # Construct system prompt with grounding context
    full_system_prompt = settings.SHOES_STORE_SYSTEM_PROMPT
    if inventory_context:
        full_system_prompt += f"\n\n[RETRIEVED INVENTORY DATA (DO NOT FABRICATE DATA BEYOND THIS)]:\n{inventory_context}"
    if rag_context:
        full_system_prompt += f"\n\n[RETRIEVED STORE POLICY KNOWLEDGE]:\n{rag_context}"

    try:
        async with AsyncGroq(api_key=api_key) as client:
            response = await client.chat.completions.create(
                model=settings.MAIN_MODEL,
                messages=[
                    {"role": "system", "content": full_system_prompt},
                    {"role": "user", "content": approved_input}
                ],
                temperature=0.7,
                max_tokens=800
            )

        elapsed_ms = (time.time() - start_time) * 1000
        metrics_collector.record_assistant_latency(elapsed_ms)

        content = response.choices[0].message.content
        if not content:
            return "I apologize, but I couldn't generate a response. Please try again."
            
        return content

    except Exception as exc:
        elapsed_ms = (time.time() - start_time) * 1000
        metrics_collector.record_assistant_latency(elapsed_ms)
        logger.error(f"Main Assistant LLM call failed: {type(exc).__name__}: {exc}")
        raise RuntimeError("Service temporarily unavailable. Please try again later.")
