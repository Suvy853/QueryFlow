import psycopg
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("❌ DATABASE_URL not found in .env file")
    exit(1)

try:
    print("⏳ Testing database connection...")
    conn = psycopg.connect(DATABASE_URL)
    cursor = conn.cursor()
    
    # Test 1: Check tables exist
    cursor.execute("""
        SELECT COUNT(*) FROM information_schema.tables 
        WHERE table_schema = 'public'
    """)
    table_count = cursor.fetchone()[0]
    print(f"✅ Connection successful! Found {table_count} tables")
    
    # Test 2: Check table structure (sample)
    cursor.execute("SELECT COUNT(*) FROM companies")
    company_count = cursor.fetchone()[0]
    print(f"✅ Companies table: {company_count} rows")
    
    cursor.execute("SELECT COUNT(*) FROM regions")
    region_count = cursor.fetchone()[0]
    print(f"✅ Regions table: {region_count} rows")
    
    print("\n✅ All tests passed! Ready for data generation.")
    
    cursor.close()
    conn.close()
    
except Exception as e:
    print(f"❌ Error: {e}")