import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from app.database import search_products, get_product_by_id, get_all_products

logger = logging.getLogger("security_pipeline")

class SearchProductsInput(BaseModel):
    query: Optional[str] = Field(None, description="Search term for shoe model or description.")
    category: Optional[str] = Field(None, description="Shoe category (e.g. Running, Walking, Trail, Casual).")
    size: Optional[float] = Field(None, description="Target shoe size (e.g. 10.0, 9.5).")
    max_price: Optional[float] = Field(None, description="Maximum budget price limit.")

def execute_product_search(query: Optional[str] = None, category: Optional[str] = None, size: Optional[float] = None, max_price: Optional[float] = None) -> str:
    """
    Safely executes database inventory search and formats result for Main Assistant context.
    """
    try:
        # Validate arguments using Pydantic schema
        valid_input = SearchProductsInput(query=query, category=category, size=size, max_price=max_price)
        results = search_products(
            query=valid_input.query,
            category=valid_input.category,
            size=valid_input.size,
            max_price=valid_input.max_price
        )
        
        if not results:
            return "DATABASE RESULT: No matching SoleMate shoe products found in inventory for the specified criteria."
            
        formatted_list = []
        for p in results:
            formatted_list.append(
                f"- Brand: {p['brand']} | Model: {p['model']} | Category: {p['category']} | Size: {p['size']} | "
                f"Color: {p['color']} | Price: ${p['price']} | Stock: {p['stock_quantity']} units in stock."
            )
            
        return "RETRIEVED LIVE INVENTORY DATA:\n" + "\n".join(formatted_list)
        
    except Exception as exc:
        logger.error(f"Tool execution error: {exc}")
        return "DATABASE RESULT: Unable to search inventory at this moment."

def execute_check_inventory(model_name: str, size: float) -> str:
    """Checks stock quantity for a specific shoe model and size."""
    results = search_products(query=model_name, size=size)
    if not results:
        return f"DATABASE RESULT: SoleMate '{model_name}' in size {size} is currently out of stock."
    
    match = results[0]
    return f"DATABASE RESULT: SoleMate '{match['model']}' (Size {match['size']}, Color: {match['color']}) is IN STOCK with {match['stock_quantity']} pairs available at ${match['price']}."
