import psycopg
from typing import List, Dict, Tuple

DANGEROUS_KEYWORDS = ['DROP', 'DELETE', 'INSERT', 'UPDATE', 'TRUNCATE', 'ALTER', 'CREATE']

def validate_sql(sql_query: str) -> Tuple[bool, str]:
    sql_upper = sql_query.upper()
    
    for keyword in DANGEROUS_KEYWORDS:
        if keyword in sql_upper:
            return False, f"Dangerous keyword: {keyword}"
    
    if not sql_upper.strip().startswith('SELECT'):
        return False, "Only SELECT queries allowed"
    
    if '--' in sql_query or '/*' in sql_query:
        return False, "Suspicious comment syntax"
    
    return True, ""

def execute_sql(sql_query: str, db_url: str, limit: int = 1000) -> Tuple[List[Dict], int, str]:
    # Validate
    is_safe, error_msg = validate_sql(sql_query)
    if not is_safe:
        return [], 0, error_msg
    
    # Add LIMIT if missing
    if 'LIMIT' not in sql_query.upper():
        sql_query = f"{sql_query.rstrip(';')} LIMIT {limit}"
    
    try:
        conn = psycopg.connect(db_url)
        cursor = conn.cursor()
        
        cursor.execute(sql_query)  # type: ignore
        
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = cursor.fetchall()
        results = [dict(zip(columns, row)) for row in rows]
        
        cursor.close()
        conn.close()
        
        return results, len(results), ""
    
    except Exception as e:
        return [], 0, f"Query failed: {str(e)}"