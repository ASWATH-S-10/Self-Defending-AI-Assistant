import sqlite3
import os
from pathlib import Path
from typing import List, Optional, Dict, Any
from app.config import settings

def get_db_connection():
    """Establishes a connection to the SQLite database with row factory enabled."""
    db_path = settings.DB_PATH
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema and seeds initial shoe product data."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        brand TEXT NOT NULL,
        model TEXT NOT NULL,
        category TEXT NOT NULL,
        gender TEXT NOT NULL,
        age_group TEXT NOT NULL,
        size REAL NOT NULL,
        color TEXT NOT NULL,
        price REAL NOT NULL,
        stock_quantity INTEGER NOT NULL,
        description TEXT NOT NULL,
        features TEXT NOT NULL
    );
    """)
    
    # Check if table already has data
    cursor.execute("SELECT COUNT(*) FROM products;")
    count = cursor.fetchone()[0]
    
    if count == 0:
        sample_products = [
            ("SoleMate", "Velocity Pro Runner", "Running", "Unisex", "Adult", 10.0, "Black/Neon Lime", 129.99, 15, "Premium neutral running shoe with responsive cushioning.", "Lightweight mesh, carbon plate, high durability outsole"),
            ("SoleMate", "Velocity Pro Runner", "Running", "Unisex", "Adult", 9.0, "Blue/White", 129.99, 8, "Premium neutral running shoe with responsive cushioning.", "Lightweight mesh, carbon plate, high durability outsole"),
            ("SoleMate", "Velocity Pro Runner", "Running", "Unisex", "Adult", 8.0, "Black/Neon Lime", 129.99, 12, "Premium neutral running shoe with responsive cushioning.", "Lightweight mesh, carbon plate, high durability outsole"),
            ("SoleMate", "CloudStrider Foam", "Running", "Women", "Adult", 7.0, "Rose Pink", 119.95, 20, "Maximum cushion plush daily trainer for long miles.", "Ultra-soft EVA midsole, breathable upper, reflective accents"),
            ("SoleMate", "CloudStrider Foam", "Running", "Men", "Adult", 10.5, "Charcoal Gray", 119.95, 10, "Maximum cushion plush daily trainer for long miles.", "Ultra-soft EVA midsole, breathable upper, reflective accents"),
            ("SoleMate", "TrailBlazer GX", "Trail Running", "Unisex", "Adult", 11.0, "Forest Green/Orange", 139.99, 6, "Rugged waterproof trail shoe built for technical terrains.", "Vibram lugged outsole, GORE-TEX lining, rock defense plate"),
            ("SoleMate", "TrailBlazer GX", "Trail Running", "Unisex", "Adult", 10.0, "Forest Green/Orange", 139.99, 4, "Rugged waterproof trail shoe built for technical terrains.", "Vibram lugged outsole, GORE-TEX lining, rock defense plate"),
            ("SoleMate", "Urban Walker Classic", "Walking", "Unisex", "Adult", 9.5, "White/Navy", 89.99, 25, "All-day comfort walking shoe with ergonomic arch support.", "Orthotic footbed, slip-resistant rubber, memory foam collar"),
            ("SoleMate", "Urban Walker Classic", "Walking", "Women", "Adult", 6.5, "All White", 89.99, 18, "All-day comfort walking shoe with ergonomic arch support.", "Orthotic footbed, slip-resistant rubber, memory foam collar"),
            ("SoleMate", "Street Flex Sneaker", "Casual", "Men", "Adult", 10.0, "Tan Leather", 99.00, 14, "Stylish lifestyle sneaker suitable for office and weekend wear.", "Full-grain leather, vulcanized rubber sole, cushioned heel cup"),
            ("SoleMate", "Court Ace Tennis", "Tennis", "Unisex", "Adult", 10.0, "White/Green", 109.99, 9, "Lateral stability tennis court shoe engineered for hard courts.", "Reinforced toe cap, non-marking outsole, midfoot shank"),
            ("SoleMate", "Sprint Flyer Light", "Running", "Men", "Adult", 10.0, "Solar Yellow", 149.99, 5, "Ultra-lightweight marathon race day shoe.", "Minimalist upper, ultra-responsive nitrogen foam"),
            ("SoleMate", "Sprint Flyer Light", "Running", "Women", "Adult", 8.5, "Cyan Blue", 149.99, 7, "Ultra-lightweight marathon race day shoe.", "Minimalist upper, ultra-responsive nitrogen foam"),
            ("SoleMate", "Junior Dash Racer", "Kids", "Kids", "Youth", 5.0, "Red/Black", 59.99, 30, "Durable kids running shoe with easy hook-and-loop closure.", "Reinforced toe box, non-marking traction, washable mesh")
        ]
        
        cursor.executemany("""
        INSERT INTO products (brand, model, category, gender, age_group, size, color, price, stock_quantity, description, features)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, sample_products)
        
        conn.commit()
    
    conn.close()

def search_products(
    query: Optional[str] = None,
    category: Optional[str] = None,
    size: Optional[float] = None,
    max_price: Optional[float] = None
) -> List[Dict[str, Any]]:
    """Search products using safe parameterized SQL queries."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    sql = "SELECT * FROM products WHERE 1=1"
    params = []
    
    if size is not None:
        sql += " AND size = ?"
        params.append(size)
        
    if category:
        sql += " AND LOWER(category) LIKE ?"
        params.append(f"%{category.lower()}%")
        
    if max_price is not None:
        sql += " AND price <= ?"
        params.append(max_price)
        
    if query:
        sql += " AND (LOWER(model) LIKE ? OR LOWER(description) LIKE ? OR LOWER(category) LIKE ?)"
        q = f"%{query.lower()}%"
        params.extend([q, q, q])
        
    sql += " LIMIT 10;"
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

def get_product_by_id(product_id: int) -> Optional[Dict[str, Any]]:
    """Fetch product details by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_all_products() -> List[Dict[str, Any]]:
    """Return all products in inventory."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products ORDER BY id ASC;")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# Automatically initialize database upon import
init_db()
