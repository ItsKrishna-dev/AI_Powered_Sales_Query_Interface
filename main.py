import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
import uvicorn
import re
from datetime import datetime
import google.generativeai as genai

# Initialize FastAPI app
app = FastAPI(
    title="AI-Powered Sales Chatbot",
    description="Advanced chatbot with intelligent SQL generation using Google Gemini",
    version="3.0.0"
)

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "your-gemini-api-key-here")
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')


# Models for API requests and responses
class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    question: str
    sql_query: str
    results: List[Dict[str, Any]]
    formatted_response: str
    generation_method: str  # "rule_based" or "ai_generated"


class DatabaseInfo(BaseModel):
    tables: List[str]
    schema: str


# Database connection helper
def get_db_connection():
    conn = sqlite3.connect('sales.db')
    conn.row_factory = sqlite3.Row
    return conn


# Get database schema with sample data
def get_enhanced_database_schema():
    # Get comprehensive database schema with sample data for better AI context
    try:
        conn = sqlite3.connect('sales.db')
        cursor = conn.cursor()

        # Get table names
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [table[0] for table in cursor.fetchall()]

        # Get sample data for each table to help AI understand data patterns
        sample_data = {}
        for table in tables:
            try:
                cursor.execute(f"SELECT * FROM {table} LIMIT 3")
                rows = cursor.fetchall()
                if rows:
                    columns = [description[0] for description in cursor.description]
                    sample_data[table] = {
                        "columns": columns,
                        "sample_rows": [dict(row) for row in rows]
                    }
            except:
                continue

        # schema with actual data context
        schema_info = f"""
DATABASE: E-commerce Sales Analytics Database

TABLES AND RELATIONSHIPS:

1. CATEGORIES (category_id, category_name, parent_category_id, description, commission_rate, is_active, created_date)
   - Hierarchical structure with parent-child relationships
   - Sample data: {sample_data.get('categories', {}).get('sample_rows', [])}

2. PRODUCTS (product_id, product_name, sku, category_id, cost_price, selling_price, mrp, brand, weight_kg, dimensions, description, min_stock_level, max_stock_level, is_active, launch_date, warranty_months)
   - Links to categories via category_id
   - Sample data: {sample_data.get('products', {}).get('sample_rows', [])}

3. CUSTOMERS (customer_id, first_name, last_name, email, phone, date_of_birth, gender, customer_type, city, state, country, registration_date, last_login_date, total_lifetime_value, loyalty_points, is_active)
   - Customer types: Regular, Premium, VIP, Corporate
   - Sample data: {sample_data.get('customers', {}).get('sample_rows', [])}

4. ORDERS (order_id, order_number, customer_id, order_date, order_status, payment_method, payment_status, subtotal, tax_amount, discount_amount, shipping_cost, total_amount, expected_delivery_date, actual_delivery_date, notes, created_at, updated_at)
   - Order statuses: Pending, Confirmed, Processing, Shipped, Delivered, Cancelled, Returned
   - Sample data: {sample_data.get('orders', {}).get('sample_rows', [])}

5. ORDER_ITEMS (order_item_id, order_id, product_id, quantity, unit_price, discount_percent, line_total)
   - Junction table linking orders to products
   - Sample data: {sample_data.get('order_items', {}).get('sample_rows', [])}

KEY BUSINESS RULES:
- Revenue calculations should use orders with order_status = 'Delivered'
- Customer lifetime value is pre-calculated in customers.total_lifetime_value
- Product prices: cost_price < selling_price <= mrp
- Date formats: Use strftime() for date operations
- Currency: All amounts in Indian Rupees (₹)

COMMON QUERY PATTERNS:
- Sales analysis: JOIN orders with order_items and products
- Customer analysis: JOIN customers with orders
- Product performance: JOIN products with order_items and orders
- Category analysis: JOIN categories with products
"""

        conn.close()
        return {"tables": tables, "schema": schema_info, "sample_data": sample_data}

    except Exception as e:
        return {"tables": [], "schema": f"Error: {str(e)}", "sample_data": {}}


# SQL Security validation
def is_safe_sql_query(query: str) -> bool:
    query = query.strip().upper()
    if not query.startswith('SELECT'):
        return False
    dangerous_keywords = [
        'DROP', 'DELETE', 'INSERT', 'UPDATE', 'ALTER', 'CREATE',
        'TRUNCATE', 'REPLACE', 'EXEC', 'EXECUTE', '--', '/*', '*/',
        'PRAGMA', 'ATTACH', 'DETACH', 'VACUUM', 'REINDEX'
    ]
    for keyword in dangerous_keywords:
        if f' {keyword} ' in f' {query} ' or query.endswith(f' {keyword}'):
            return False
    # Additional validation: must contain FROM clause
    if 'FROM' not in query:
        return False
    return True
# Validate SQL syntax
def validate_sql_syntax(sql_query: str) -> tuple[bool, str]:
    try:
        # Basic checks first
        if not sql_query or len(sql_query.strip()) < 10:
            return False, "Query too short or empty"
        if not sql_query.upper().strip().startswith('SELECT'):
            return False, "Query must start with SELECT"
        if 'FROM' not in sql_query.upper():
            return False, "Query must contain FROM clause"
        # Test with actual database
        conn = get_db_connection()
        cursor = conn.cursor()

        # Use EXPLAIN to validate without executing
        cursor.execute(f"EXPLAIN QUERY PLAN {sql_query}")
        conn.close()
        return True, "Valid"
    except sqlite3.Error as e:
        error_msg = str(e).lower()
        if 'no such table' in error_msg:
            return False, f"Table does not exist: {e}"
        elif 'no such column' in error_msg:
            return False, f"Column does not exist: {e}"
        else:
            return False, f"SQL syntax error: {e}"
    except Exception as e:
        return False, f"Validation error: {e}"

def generate_sql_with_ai(question: str, schema_info: dict) -> tuple[str, str]:
    # Generate SQL using enhanced AI prompting with SQLite-specific constraints
    # Get actual table structure for better context
    conn = get_db_connection()
    cursor = conn.cursor()
    # Get actual column names for each table
    table_info = {}
    for table in ['categories', 'products', 'customers', 'orders', 'order_items']:
        try:
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [row[1] for row in cursor.fetchall()]
            table_info[table] = columns
        except:
            continue
    conn.close()

    # Enhanced prompt with SQLite-specific constraints
    prompt = f"""You are a SQLite expert. Generate a COMPLETE and VALID SQLite SELECT query.

DATABASE SCHEMA:
categories: {table_info.get('categories', [])}
products: {table_info.get('products', [])}
customers: {table_info.get('customers', [])}
orders: {table_info.get('orders', [])}
order_items: {table_info.get('order_items', [])}

SQLITE-SPECIFIC RULES:
1. Use ONLY SQLite functions: AVG(), COUNT(), SUM(), MIN(), MAX(), ROUND()
2. NO STDEV, STDDEV, or other non-SQLite functions
3. For standard deviation, use: SQRT(AVG(column * column) - AVG(column) * AVG(column))
4. Use proper SQLite date functions: strftime('%Y-%m', date_column)
5. Always complete GROUP BY and ORDER BY clauses
6. Use table aliases: c=customers, o=orders, p=products, cat=categories, oi=order_items
7. For customer names: c.first_name || ' ' || c.last_name AS customer_name
8. Output ONLY the complete SQL query - no explanations

SQLITE FUNCTION EXAMPLES:
- Standard deviation: SELECT SQRT(AVG(amount * amount) - AVG(amount) * AVG(amount)) FROM table
- Percentage: SELECT (value1 * 100.0 / value2) AS percentage FROM table
- Date grouping: SELECT strftime('%Y-%m', date_col) AS month FROM table

QUESTION: {question}

COMPLETE SQLITE QUERY:"""

    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.02,  # Even lower temperature for consistency
                max_output_tokens=300,  # Reduced to prevent overly complex queries
                top_p=0.6   # Limits token diversity
            )
        )
        sql_query = response.text.strip()
        # Enhanced cleanup
        sql_query = re.sub(r'```sql', '', sql_query)
        sql_query = re.sub(r'```', '', sql_query)
        sql_query = sql_query.strip()

        # Extract only the SQL query part
        sql_query = extract_clean_sql(sql_query)

        # Fix SQLite-specific issues
        sql_query = fix_sqlite_compatibility(sql_query)

        # Fix common incomplete patterns
        sql_query = fix_incomplete_sql(sql_query)

        # Validate completeness and SQLite compatibility
        if is_sql_complete(sql_query) and is_sqlite_compatible(sql_query):
            return sql_query, "ai_generated"
        else:
            print(f"Invalid/Incomplete SQL generated: {sql_query}")
        return generate_intelligent_fallback(question), "fallback_improved"
    except Exception as e:
        print(f"AI generation error: {e}")
        return generate_intelligent_fallback(question), "fallback"

def extract_clean_sql(raw_text: str) -> str:
    # Extract clean SQL from potentially messy AI output
    lines = raw_text.split('\n')
    sql_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Stop at explanatory text
        if any(phrase in line.lower() for phrase in [
            'this query', 'explanation', 'note that', 'assumes', 'the above',
            'this sql', 'here\'s', 'the query', 'this will', 'you can'
        ]):
            break

        # Include SQL content only
        if (line.upper().startswith(('SELECT', 'FROM', 'WHERE', 'JOIN', 'LEFT', 'RIGHT', 'INNER',
                                     'GROUP', 'ORDER', 'HAVING', 'LIMIT', 'UNION')) or
                line.startswith(('  ', '\t')) or  # Indented continuation
                any(keyword in line.upper() for keyword in
                    ['SELECT', 'FROM', 'WHERE', 'JOIN', 'GROUP', 'ORDER', 'HAVING'])):
            sql_lines.append(line)

    if sql_lines:
        return ' '.join(sql_lines)
    else:
        # Fallback: find first complete SELECT
        for line in lines:
            if line.strip().upper().startswith('SELECT') and 'FROM' in line.upper():
                return line.strip()
        return raw_text


def fix_sqlite_compatibility(sql_query: str) -> str:
    # Fix SQLite compatibility issues
    # Replace non-SQLite functions
    replacements = {
        'STDEV(': 'SQRT(AVG(',
        'STDDEV(': 'SQRT(AVG(',
        'STANDARD_DEVIATION(': 'SQRT(AVG(',
    }
    for old, new in replacements.items():
        sql_query = sql_query.replace(old, new)
    # Fix malformed parentheses in calculations
    sql_query = re.sub(r'\)\s*\)\s*\*\s*100\.0\s*/\s*SUM\(', ') * 100.0 / SUM(', sql_query)
    # Remove extra closing parentheses
    sql_query = re.sub(r'\)\s*\)\s*AS', ') AS', sql_query)
    return sql_query

def is_sqlite_compatible(sql_query: str) -> bool:
    # Check if query uses only SQLite-compatible functions
    incompatible_functions = [
        'STDEV', 'STDDEV', 'STANDARD_DEVIATION', 'VARIANCE', 'VAR_POP', 'VAR_SAMP',
        'MEDIAN', 'MODE', 'PERCENTILE', 'RANK', 'DENSE_RANK', 'ROW_NUMBER'
    ]
    upper_query = sql_query.upper()
    for func in incompatible_functions:
        if func in upper_query:
            return False
    return True

def generate_intelligent_fallback(question: str) -> str:
    # Generate intelligent fallback queries based on question analysis
    question_lower = question.lower()
    # Statistical queries
    if any(word in question_lower for word in ['standard deviation', 'stdev', 'variance']):
        return """SELECT AVG(o.total_amount) AS avg_order_value,
                         MIN(o.total_amount) AS min_order_value,
                         MAX(o.total_amount) AS max_order_value,
                         COUNT(o.order_id)   AS total_orders
                  FROM orders o
                  WHERE o.order_status = 'Delivered'"""

    # Growth/comparison queries
    elif any(word in question_lower for word in ['growth', 'compare', 'trend', 'percentage']):
        return """SELECT strftime('%Y', o.order_date) AS year,
                    COUNT(o.order_id) AS total_orders,
                    SUM(o.total_amount) AS total_revenue,
                    AVG(o.total_amount) AS avg_order_value
                  FROM orders o
                  WHERE o.order_status = 'Delivered'
                    AND strftime('%Y' \
                      , o.order_date) IN ('2024' \
                      , '2025')
                  GROUP BY strftime('%Y', o.order_date)
                  ORDER BY year"""

    # Customer behavior queries
    elif 'customer' in question_lower and any(word in question_lower for word in ['repeat', 'retention', 'behavior']):
        return """SELECT c.customer_type, \
                         COUNT(DISTINCT c.customer_id) AS customer_count, \
                         AVG(o.total_amount)           AS avg_order_value, \
                         COUNT(o.order_id)             AS total_orders
                  FROM customers c
                           JOIN orders o ON c.customer_id = o.customer_id
                  WHERE o.order_status = 'Delivered'
                  GROUP BY c.customer_type
                  ORDER BY avg_order_value DESC"""

    # Category analysis
    elif 'category' in question_lower or 'product' in question_lower:
        return """SELECT cat.category_name, \
                         COUNT(DISTINCT p.product_id) AS product_count, \
                         AVG(oi.discount_percent)     AS avg_discount, \
                         SUM(oi.line_total)           AS total_revenue
                  FROM categories cat
                           JOIN products p ON cat.category_id = p.category_id
                           JOIN order_items oi ON p.product_id = oi.product_id
                           JOIN orders o ON oi.order_id = o.order_id
                  WHERE o.order_status = 'Delivered'
                  GROUP BY cat.category_id, cat.category_name
                  ORDER BY total_revenue DESC"""
    else:
        return "SELECT COUNT(*) AS total_records FROM orders"

# Enhanced fixing of incomplete SQL patterns
def fix_incomplete_sql(sql_query: str) -> str:
    # Fix incomplete GROUP BY
    if re.search(r'GROUP BY\s*$', sql_query, re.IGNORECASE):
        sql_query = re.sub(r'GROUP BY\s*$', '', sql_query, flags=re.IGNORECASE)

    # Fix incomplete ORDER BY
    if re.search(r'ORDER BY\s*$', sql_query, re.IGNORECASE):
        sql_query = re.sub(r'ORDER BY\s*$', '', sql_query, flags=re.IGNORECASE)

    # Fix incomplete HAVING
    if re.search(r'HAVING\s*$', sql_query, re.IGNORECASE):
        sql_query = re.sub(r'HAVING\s*$', '', sql_query, flags=re.IGNORECASE)

    # Fix incomplete WHERE
    if re.search(r'WHERE\s*$', sql_query, re.IGNORECASE):
        sql_query = re.sub(r'WHERE\s*$', '', sql_query, flags=re.IGNORECASE)

    # Fix missing SELECT columns
    if sql_query.upper().startswith('SELECT FROM'):
        sql_query = sql_query.replace('SELECT FROM', 'SELECT * FROM', 1)

    # Fix malformed JOIN syntax
    sql_query = re.sub(r'JOIN\s+JOIN', 'JOIN', sql_query, flags=re.IGNORECASE)

    # Remove trailing semicolons that might cause issues
    sql_query = sql_query.rstrip(';')

    return sql_query.strip()


def is_sql_complete(sql_query: str) -> bool:
    # Check if SQL query is complete and valid
    if not sql_query or len(sql_query) < 10:
        return False
    upper_query = sql_query.upper()
    # Must start with SELECT
    if not upper_query.startswith('SELECT'):
        return False
    # Must have FROM
    if 'FROM' not in upper_query:
        return False
    # Check for incomplete clauses
    incomplete_patterns = [
        ' GROUP BY$', ' ORDER BY$', ' HAVING$', ' WHERE$',
        ' AND$', ' OR$', ' JOIN$', ' ON$'
    ]
    for pattern in incomplete_patterns:
        if re.search(pattern, upper_query):
            return False
    # Check for missing SELECT columns
    if upper_query.startswith('SELECT FROM'):
        return False
    return True


def generate_fallback_query(question: str) -> str:
    # Generate intelligent fallback queries based on question content
    question_lower = question.lower()
    if 'customer' in question_lower and 'category' in question_lower:
        return """SELECT c.first_name || ' ' || c.last_name AS customer_name,
                         COUNT(DISTINCT cat.category_id)    AS categories_ordered
                  FROM customers c
                           JOIN orders o ON c.customer_id = o.customer_id
                           JOIN order_items oi ON o.order_id = oi.order_id
                           JOIN products p ON oi.product_id = p.product_id
                           JOIN categories cat ON p.category_id = cat.category_id
                  WHERE o.order_status = 'Delivered'
                  GROUP BY c.customer_id, c.first_name, c.last_name
                  ORDER BY categories_ordered DESC LIMIT 10"""

    elif 'discount' in question_lower and 'category' in question_lower:
        return """SELECT cat.category_name,
                         AVG(oi.discount_percent) AS avg_discount_rate,
                         COUNT(oi.order_item_id)  AS total_items
                  FROM categories cat
                           JOIN products p ON cat.category_id = p.category_id
                           JOIN order_items oi ON p.product_id = oi.product_id
                  WHERE oi.discount_percent > 0
                  GROUP BY cat.category_id, cat.category_name
                  ORDER BY avg_discount_rate DESC"""

    elif 'delhi' in question_lower and 'gaming' in question_lower:
        return """SELECT c.first_name || ' ' || c.last_name AS customer_name,
                         c.loyalty_points,
                         SUM(o.total_amount)                AS total_spent
                  FROM customers c
                           JOIN orders o ON c.customer_id = o.customer_id
                           JOIN order_items oi ON o.order_id = oi.order_id
                           JOIN products p ON oi.product_id = p.product_id
                           JOIN categories cat ON p.category_id = cat.category_id
                  WHERE c.city = 'Delhi'
                    AND cat.category_name LIKE '%Gaming%'
                    AND c.loyalty_points > 2000
                    AND o.order_status = 'Delivered'
                  GROUP BY c.customer_id, c.first_name, c.last_name, c.loyalty_points
                  ORDER BY total_spent DESC"""

    else:
        return "SELECT COUNT(*) AS total_records FROM orders"


# rule-based patterns (for very basic queries)
def check_basic_patterns(question: str) -> tuple[str, str]:
    # Check for only the most basic patterns, let AI handle everything else
    question_lower = question.lower().strip()

    # Only handle extremely simple counting queries
    if question_lower in ["how many customers", "count customers", "total customers"]:
        return "SELECT COUNT(*) AS total_customers FROM customers WHERE is_active = 1", "rule_based"

    elif question_lower in ["how many orders", "count orders", "total orders"]:
        return "SELECT COUNT(*) AS total_orders FROM orders", "rule_based"

    elif question_lower in ["how many products", "count products", "total products"]:
        return "SELECT COUNT(*) AS total_products FROM products WHERE is_active = 1", "rule_based"

    # Let AI handle everything else
    return None, "ai_required"


# Main SQL generation function
def generate_sql_from_natural_language(question: str, schema_info: dict) -> tuple[str, str]:
    # Check basic patterns first
    basic_sql, method = check_basic_patterns(question)
    if basic_sql:
        return basic_sql, method
    # Try AI generation
    sql_query, method = generate_sql_with_ai(question, schema_info)
    # Validate the generated SQL
    is_valid, error_msg = validate_sql_syntax(sql_query)
    if not is_valid:
        print(f"Generated SQL validation failed: {error_msg}")
        print(f"Failed query: {sql_query}")

        # Try a simpler fallback based on question keywords
        if 'customer' in question.lower():
            return "SELECT customer_id, first_name, last_name FROM customers LIMIT 10", "fallback"
        elif 'product' in question.lower():
            return "SELECT product_id, product_name, selling_price FROM products LIMIT 10", "fallback"
        elif 'order' in question.lower():
            return "SELECT order_id, order_date, total_amount FROM orders LIMIT 10", "fallback"
        else:
            return "SELECT COUNT(*) AS total_records FROM orders", "fallback"
    return sql_query, method

# Execute SQL query safely
def execute_sql_query(sql_query: str) -> List[Dict[str, Any]]:
    if not is_safe_sql_query(sql_query):
        raise HTTPException(status_code=400, detail="Unsafe SQL query detected")
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(sql_query)
        columns = [description[0] for description in cursor.description] if cursor.description else []
        results = []
        for row in cursor.fetchall():
            row_dict = {}
            for i, value in enumerate(row):
                if i < len(columns):
                    row_dict[columns[i]] = value
            results.append(row_dict)
        conn.close()
        return results
    except sqlite3.Error as e:
        raise HTTPException(status_code=400, detail=f"SQL execution error: {str(e)}")

# result formatting
def format_results_to_text(results: List[Dict[str, Any]], question: str) -> str:
    if not results:
        return "No results found for your query."
    # Single value result
    if len(results) == 1 and len(results[0]) == 1:
        value = list(results[0].values())[0]
        if isinstance(value, (int, float)):
            if any(word in question.lower() for word in
                   ["revenue", "total", "amount", "value", "price", "cost", "spent"]):
                return f"Result: ₹{value:,.2f}"
            else:
                return f"Result: {value:,}"
        else:
            return f"Result: {value}"

    # Multiple results with smart formatting
    formatted_text = "Query Results:\n\n"
    headers = list(results[0].keys())

    # Create header row
    formatted_text += " | ".join([h.replace('_', ' ').title() for h in headers]) + "\n"
    formatted_text += "-" * (sum(len(h) for h in headers) + len(headers) * 3) + "\n"

    # Format data rows
    for row in results[:25]:  # Limit to 25 rows for readability
        row_values = []
        for key in headers:
            value = row.get(key, None)
            if isinstance(value, float):
                if any(word in key.lower() for word in
                       ["price", "amount", "cost", "value", "revenue", "total", "spent"]):
                    row_values.append(f"₹{value:,.2f}")
                else:
                    row_values.append(f"{value:.2f}")
            elif isinstance(value, int):
                row_values.append(f"{value:,}")
            else:
                row_values.append(str(value) if value is not None else "N/A")
        formatted_text += " | ".join(row_values) + "\n"

    if len(results) > 25:
        formatted_text += f"\n... and {len(results) - 25} more rows"
    return formatted_text

# API Routes
@app.get("/")
async def root():
    return {
        "message": "AI-Powered Sales Chatbot",
        "description": "Advanced natural language to SQL conversion using Google Gemini",
        "status": "running",
        "version": "3.0.0",
        "features": ["AI-first SQL generation", "Minimal rule dependency", "Enhanced validation"],
        "endpoints": {
            "/query": "POST - Ask any question about sales data",
            "/schema": "GET - Get database schema information",
            "/health": "GET - Health check",
            "/docs": "GET - API documentation"
        }
    }

@app.get("/schema", response_model=DatabaseInfo)
async def get_schema():
    schema_data = get_enhanced_database_schema()
    return DatabaseInfo(
        tables=schema_data["tables"],
        schema=schema_data["schema"]
    )


@app.post("/query", response_model=QueryResponse)
async def query_sales_data(request: QueryRequest):
    # Process natural language queries with AI-first approach
    try:
        # Get enhanced database schema
        schema_info = get_enhanced_database_schema()

        # Generate SQL using AI-first approach
        sql_query, generation_method = generate_sql_from_natural_language(request.question, schema_info)
        print(f"Generated SQL ({generation_method}): {sql_query}")

        # Execute the SQL query
        results = execute_sql_query(sql_query)

        # Format results for human consumption
        formatted_response = format_results_to_text(results, request.question)

        return QueryResponse(
            question=request.question,
            sql_query=sql_query,
            results=results,
            formatted_response=formatted_response,
            generation_method=generation_method
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/health")
async def health_check():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
        table_count = cursor.fetchone()[0]
        try:
            test_response = model.generate_content("Say 'AI Ready'")
            ai_status = "operational" if test_response.text else "limited"
        except:
            ai_status = "unavailable"
        cursor.execute("SELECT COUNT(*) FROM orders")
        order_count = cursor.fetchone()[0] if table_count > 0 else 0
        conn.close()
        return {
            "status": "healthy",
            "database": "connected",
            "ai_engine": ai_status,
            "tables": table_count,
            "total_orders": order_count,
            "capabilities": ["natural_language_sql", "advanced_analytics", "business_intelligence"],
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    print("Starting AI-Powered Sales Chatbot")
    print("Ensure GEMINI_API_KEY is properly configured!")
    print("API available at: http://localhost:8000")
    print("Documentation: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)