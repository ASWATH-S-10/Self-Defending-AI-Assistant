from typing import Optional

STORE_POLICIES_KNOWLEDGE = {
    "returns": (
        "SOLEMATE RETURN POLICY:\n"
        "- We offer a 30-day hassle-free return and exchange policy for unworn items in original packaging.\n"
        "- Free return shipping is provided for all registered account members.\n"
        "- Refunds are issued to original payment methods within 3-5 business days of receiving returned items."
    ),
    "shipping": (
        "SOLEMATE SHIPPING POLICY:\n"
        "- Standard Shipping: 3-5 business days ($5.99, or FREE on orders over $75).\n"
        "- Express Shipping: 2 business days ($14.99).\n"
        "- Overnight Delivery: Available for select locations ($24.99)."
    ),
    "sizing": (
        "SOLEMATE SIZE GUIDE & FITTING:\n"
        "- All SoleMate shoes run true to US standard athletic sizing.\n"
        "- For running shoes, we recommend sizing up 0.5 size if you prefer extra toe box room during long distance runs.\n"
        "- Wide width (2E) options are available for selected Velocity Pro and CloudStrider models."
    ),
    "faq": (
        "SOLEMATE STORE FAQS & HOURS:\n"
        "- Customer Service Hours: Monday - Friday 8:00 AM - 8:00 PM EST.\n"
        "- Store Locations: We have retail stores in New York, Los Angeles, Chicago, and Austin.\n"
        "- Cleaning Guide: Hand wash mesh uppers with mild detergent and cold water; air dry away from direct heat."
    )
}

def retrieve_store_knowledge(query: str) -> Optional[str]:
    """
    Simple RAG keyword search matching user questions to store policies and size guides.
    Returns knowledge snippet if relevant, or None if query is not policy-related.
    """
    lower_q = query.lower()
    matches = []
    
    if any(k in lower_q for k in ["return", "refund", "exchange", "money back"]):
        matches.append(STORE_POLICIES_KNOWLEDGE["returns"])
        
    if any(k in lower_q for k in ["ship", "delivery", "shipping", "freight", "cost"]):
        matches.append(STORE_POLICIES_KNOWLEDGE["shipping"])
        
    if any(k in lower_q for k in ["size", "sizing", "fit", "fitting", "tight", "wide", "narrow"]):
        matches.append(STORE_POLICIES_KNOWLEDGE["sizing"])
        
    if any(k in lower_q for k in ["hour", "store", "location", "contact", "wash", "clean"]):
        matches.append(STORE_POLICIES_KNOWLEDGE["faq"])
        
    if matches:
        return "VERIFIED SOLEMATE STORE KNOWLEDGE BASE:\n" + "\n\n".join(matches)
        
    return None
