import psycopg
from pathlib import Path

# Read schema file
schema_file = Path("schema.sql")
if not schema_file.exists():
    print("❌ Error: schema.sql not found in current directory")
    exit(1)

schema_sql = schema_file.read_text()

try:
    # Step 1: Connect to default postgres database to check/create queryflow
    print("⏳ Connecting to PostgreSQL...")
    conn = psycopg.connect(
        host="localhost",
        dbname="postgres",  # Connect to default database first
        user="postgres",
        password="S@1234apna***"
    )
    conn.autocommit = True
    cursor = conn.cursor()
    
    # Step 2: Check if queryflow database exists
    cursor.execute("SELECT 1 FROM pg_database WHERE datname = 'queryflow'")
    db_exists = cursor.fetchone()
    
    if not db_exists:
        print("⏳ Creating 'queryflow' database...")
        cursor.execute("CREATE DATABASE queryflow")
        print("✅ Database created!")
    else:
        print("✅ Database 'queryflow' already exists")
    
    cursor.close()
    conn.close()
    
    # Step 3: Connect to queryflow database and load schema
    print("⏳ Connecting to 'queryflow' database...")
    import time
    time.sleep(1)  # Wait for database to be fully created
    
    conn = psycopg.connect(
        host="localhost",
        dbname="queryflow",
        user="postgres",
        password="S@1234apna***"
    )
    cursor = conn.cursor()
    
    print("⏳ Loading schema into database...")
    cursor.execute(schema_sql)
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
    
except psycopg.OperationalError as e:
    print(f"❌ Connection error: {e}")
    print("\nTroubleshooting:")
    print("1. Make sure PostgreSQL is running")
    print("2. Verify your password is correct in the script (around line 19 and 44)")
    print("3. If password is correct, try restarting PostgreSQL service")
    
except Exception as e:
    print(f"❌ Error: {e}")