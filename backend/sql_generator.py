import anthropic
import os

client = anthropic.Anthropic(api_key=os.getenv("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"))

SCHEMA_CONTEXT = """
Database tables:
- customers: customer_id, first_name, last_name, email, country, signup_date
- accounts: account_id, customer_id, account_type_id, balance, status, opened_date
- transactions: transaction_id, account_id, transaction_date, amount, transaction_type, description
- customer_segments: segment_id, customer_id, segment_name, risk_tier, lifetime_value
- daily_account_balances: balance_id, account_id, balance_date, balance_amount
- fraud_scores: fraud_score_id, account_id, score_date, fraud_score, risk_level
"""

def generate_sql(intent: str, question: str) -> str:
    try:
        prompt = f"""{SCHEMA_CONTEXT}

Question: {question}
Intent: {intent}

Generate a PostgreSQL SELECT query. Return ONLY the SQL query, no explanation."""
        
        message = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}]
        )
        
        # Extract text
        sql_query = ""
        for block in message.content:
            if hasattr(block, 'text'):
                sql_query = block.text.strip()  # type: ignore
                break
        
        if not sql_query:
            raise Exception("No SQL generated")
        
        # Clean markdown
        if sql_query.startswith("```"):
            parts = sql_query.split("```")
            sql_query = parts[1].replace("sql\n", "").strip()
        
        return sql_query
    
    except Exception as e:
        raise Exception(f"SQL generation failed: {str(e)}")