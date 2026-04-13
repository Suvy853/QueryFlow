import psycopg
from pathlib import Path
import os
from dotenv import load_dotenv

# Load .env
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("❌ Error: DATABASE_URL not found in .env")
    exit(1)

# Read schema file
schema_file = Path("data/schema.sql")
if not schema_file.exists():
    print("❌ Error: schema.sql not found")
    exit(1)

schema_sql = schema_file.read_text()

try:
    print("⏳ Connecting to database...")
    conn = psycopg.connect(DATABASE_URL)
    cursor = conn.cursor()
    
    print("⏳ Loading schema into database...")
    cursor.execute(schema_sql) # type: ignore
    conn.commit()
    
    print("✅ Schema loaded successfully!")
    
    print("\nVerifying tables...")
    cursor.execute("""
        SELECT table_name FROM information_schema.tables 
        WHERE table_schema = 'public' ORDER BY table_name
    """)
    tables = cursor.fetchall()
    print(f"✅ Created {len(tables)} tables:")
    for table in tables:
        print(f"   - {table[0]}")
    
    cursor.close()
    conn.close()
    
except Exception as e:
    print(f"❌ Error: {e}")