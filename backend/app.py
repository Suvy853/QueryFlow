import sys
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import os
import psycopg

# Load .env file FIRST
load_dotenv(override=True)

# Verify API key exists
api_key = os.getenv("ANTHROPIC_API_KEY")  # type: ignore
if not api_key:
    raise RuntimeError("ANTHROPIC_API_KEY not found in .env or environment variables")

# Verify DATABASE_URL exists
database_url = os.getenv("DATABASE_URL")  # type: ignore
if not database_url:
    raise RuntimeError("DATABASE_URL not found in .env or environment variables")

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import modules
from backend.intent_parser import parse_intent
from backend.sql_generator import generate_sql
from backend.sql_executor import execute_sql

app = FastAPI(
    title="QueryFlow",
    description="AI-powered SQL analytics chatbot",
    version="0.1.0"
)

# Mount static files
# Mount static files
static_dir = Path(__file__).parent.parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
else:
    print(f"Static directory not found at: {static_dir}")

# =======================
# Request/Response Models
# =======================
class QueryRequest(BaseModel):
    question: str

class QueryResponse(BaseModel):
    original_question: str
    intent: str
    sql_generated: str
    results: list
    row_count: int

# =======================
# Serve Frontend
# =======================
@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    try:
        frontend_dir = Path(__file__).parent.parent / "frontend"
        html_file = frontend_dir / "index.html"
        with open(html_file) as f:
            return f.read()
    except FileNotFoundError:
        return "<h1>Dashboard not found</h1>"

# =======================
# Health Check
# =======================
@app.get("/health")
async def health_check():
    try:
        conn = psycopg.connect(database_url)  # type: ignore
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        conn.close()
        return {
            "status": "healthy",
            "database": "connected",
            "version": "0.1.0"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(e)}")

# =======================
# Query Endpoint
# =======================
@app.post("/query", response_model=QueryResponse)
async def execute_query(request: QueryRequest):
    try:
        question = request.question
        
        # Step 1 - Parse intent
        intent_data = parse_intent(question)
        intent_description = intent_data.get("intent", "Unknown intent")
        
        # Step 2 - Generate SQL
        sql_query = generate_sql(intent_description, question)
        
        if not sql_query:
            raise Exception("Failed to generate SQL query")
        
        # Step 3 & 4 - Execute SQL
        results, row_count, error = execute_sql(sql_query, database_url)  # type: ignore
        
        if error:
            raise Exception(error)
        
        return QueryResponse(
            original_question=question,
            intent=intent_description,
            sql_generated=sql_query,
            results=results,
            row_count=row_count
        )
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# =======================
# Run Server
# =======================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)