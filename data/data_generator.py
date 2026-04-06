import psycopg
from faker import Faker
from dotenv import load_dotenv
import os
from datetime import datetime, timedelta
import random

# Load environment variables
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("❌ DATABASE_URL not found in .env file")
    exit(1)

fake = Faker()
random.seed(42)
Faker.seed(42)

conn = psycopg.connect(DATABASE_URL)
cursor = conn.cursor()

print("=" * 60)
print("QueryFlow Data Generation Started")
print("=" * 60)

try:
    # Clean up partial data from previous failed runs
    print("\n⏳ Cleaning up partial data from previous runs...")
    tables_to_clean = [
        'transactions', 'daily_account_balances', 'fraud_scores', 
        'account_statuses', 'transaction_flags', 'aml_alerts',
        'accounts', 'customer_segments', 'customers', 'branches'
    ]
    for table in tables_to_clean:
        cursor.execute(f"TRUNCATE TABLE {table} CASCADE")
    conn.commit()
    print("✅ Cleanup complete")
    
    # =======================
    # 1. CREATE BRANCHES (50)
    # =======================
    print("\n⏳ Creating 50 branches...")
    cursor.execute("SELECT region_id FROM regions")
    regions = [r[0] for r in cursor.fetchall()]
    
    cursor.execute("SELECT unit_id FROM business_units")
    units = [u[0] for u in cursor.fetchall()]
    
    branches = []
    for i in range(50):
        region_id = random.choice(regions)
        unit_id = random.choice(units)
        branch_name = fake.company()
        city = fake.city()
        address = fake.address().replace('\n', ', ')
        manager_name = fake.name()
        
        cursor.execute("""
            INSERT INTO branches (region_id, unit_id, branch_name, city, address, manager_name)
            VALUES (%s, %s, %s, %s, %s, %s) RETURNING branch_id
        """, (region_id, unit_id, branch_name, city, address, manager_name))
        branch_id = cursor.fetchone()[0]
        branches.append(branch_id)
    
    conn.commit()
    print(f"✅ Created {len(branches)} branches")
    
    # =======================
    # 2. CREATE 250K CUSTOMERS
    # =======================
    print("\n⏳ Creating 250,000 customers (this may take a few minutes)...")
    batch_size = 10000
    customer_ids = []
    
    for batch in range(0, 250000, batch_size):
        customers = []
        for i in range(batch_size):
            first_name = fake.first_name()
            last_name = fake.last_name()
            # Generate unique email using batch and index
            unique_id = batch + i
            email = f"customer.{unique_id}@queryflow.local"
            phone = fake.phone_number()[:20]
            customer_type = random.choice(['Personal', 'Business', 'Corporate'])
            kyc_status = random.choice(['Verified', 'Pending'])
            kyc_date = fake.date_between(start_date='-3y')
            country = random.choice(['US', 'GB', 'SG', 'BR', 'CA', 'AU'])
            signup_date = fake.date_between(start_date='-3y', end_date='today')
            
            customers.append((
                1,  # company_id
                first_name, last_name, email, phone, customer_type,
                kyc_status, kyc_date, country, signup_date, True
            ))
        
        cursor.executemany("""
            INSERT INTO customers 
            (company_id, first_name, last_name, email, phone, customer_type, 
             kyc_status, kyc_date, country, signup_date, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, customers)
        conn.commit()
        
        percent = int((batch + batch_size) / 250000 * 100)
        print(f"   {percent}% ({batch + batch_size}/250000)")
    
    # Fetch all customer IDs after creation
    print("\n⏳ Fetching customer IDs...")
    cursor.execute("SELECT customer_id FROM customers ORDER BY customer_id")
    customer_ids = [r[0] for r in cursor.fetchall()]
    print(f"✅ Created {len(customer_ids)} customers")
    
    # =======================
    # 3. CREATE CUSTOMER SEGMENTS
    # =======================
    print("\n⏳ Creating customer segments...")
    segments = []
    for customer_id in customer_ids:
        segment_name = random.choice(['Premium', 'Standard', 'Basic', 'High-Risk'])
        risk_tier = random.choice(['Low', 'Medium', 'High'])
        lifetime_value = round(random.uniform(1000, 1000000), 2)
        segment_date = fake.date_between(start_date='-2y')
        
        segments.append((customer_id, segment_name, risk_tier, lifetime_value, segment_date))
    
    cursor.executemany("""
        INSERT INTO customer_segments 
        (customer_id, segment_name, risk_tier, lifetime_value, segment_date)
        VALUES (%s, %s, %s, %s, %s)
    """, segments)
    conn.commit()
    print(f"✅ Created {len(segments)} customer segments")
    
    # =======================
    # 4. CREATE 875K ACCOUNTS
    # =======================
    print("\n⏳ Creating 875,000 accounts (this may take several minutes)...")
    cursor.execute("SELECT account_type_id FROM account_types")
    account_types = [a[0] for a in cursor.fetchall()]
    
    accounts_per_customer = 3.5  # ~875K total / 250K customers
    all_accounts = []
    
    for i, customer_id in enumerate(customer_ids):
        # Each customer gets 3-4 accounts
        num_accounts = random.choice([3, 4])
        
        for j in range(num_accounts):
            account_type_id = random.choice(account_types)
            branch_id = random.choice(branches)
            account_number = f"ACC-{customer_id:06d}-{j}"
            currency = random.choice(['USD', 'EUR', 'GBP'])
            balance = round(random.uniform(-50000, 500000), 2)
            status = random.choice(['Active', 'Frozen'])
            opened_date = fake.date_between(start_date='-3y')
            closed_date = None
            
            all_accounts.append((
                customer_id, account_type_id, branch_id, account_number, currency,
                balance, status, opened_date, closed_date
            ))
        
        if (i + 1) % 50000 == 0:
            cursor.executemany("""
                INSERT INTO accounts 
                (customer_id, account_type_id, branch_id, account_number, currency, 
                 balance, status, opened_date, closed_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, all_accounts)
            conn.commit()
            print(f"   {len(all_accounts)}/~875000 accounts created")
            all_accounts = []
    
    # Insert remaining accounts
    if all_accounts:
        cursor.executemany("""
            INSERT INTO accounts 
            (customer_id, account_type_id, branch_id, account_number, currency, 
             balance, status, opened_date, closed_date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, all_accounts)
        conn.commit()
    
    # Fetch all account IDs
    print("\n⏳ Fetching account IDs...")
    cursor.execute("SELECT account_id FROM accounts ORDER BY account_id")
    account_ids = [r[0] for r in cursor.fetchall()]
    print(f"✅ Created {len(account_ids)} accounts")
    
    # =======================
    # 5. CREATE 1M TRANSACTIONS
    # =======================
    print("\n⏳ Creating 1,000,000 transactions (this will take 5-10 minutes)...")
    cursor.execute("SELECT category_id FROM transaction_categories")
    categories = [c[0] for c in cursor.fetchall()]
    
    transactions_created = 0
    batch_size = 50000
    
    for batch in range(0, 1000000, batch_size):
        transactions = []
        
        for i in range(batch_size):
            account_id = random.choice(account_ids)
            transaction_date = fake.date_between(start_date='-3y', end_date='today')
            transaction_time = datetime.combine(
                transaction_date,
                datetime.strptime(fake.time(), "%H:%M:%S").time()
            )
            category_id = random.choice(categories)
            amount = round(random.uniform(10, 50000), 2)
            transaction_type = random.choice(['Credit', 'Debit'])
            description = fake.sentence()[:100]
            merchant_name = fake.company()[:50]
            counterparty_acct_id = random.choice(account_ids) if random.random() > 0.7 else None
            status = random.choice(['Completed', 'Pending', 'Failed'])
            fee_amount = round(random.uniform(0, 50), 2)
            
            transactions.append((
                account_id, transaction_date, transaction_time, category_id,
                amount, transaction_type, description, merchant_name,
                counterparty_acct_id, status, fee_amount
            ))
        
        cursor.executemany("""
            INSERT INTO transactions 
            (account_id, transaction_date, transaction_time, category_id, amount,
             transaction_type, description, merchant_name, counterparty_acct_id, status, fee_amount)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, transactions)
        
        conn.commit()
        transactions_created += batch_size
        percent = int(transactions_created / 1000000 * 100)
        print(f"   {percent}% ({transactions_created}/1000000)")
    
    print(f"✅ Created 1,000,000 transactions")
    
    # =======================
    # 6. CREATE DAILY BALANCES (1M+)
    # =======================
    print("\n⏳ Creating daily account balances...")
    daily_balances = []
    for account_id in account_ids[:100000]:  # Sample of accounts
        for day_offset in range(730):  # 2 years of daily balances
            balance_date = datetime.now().date() - timedelta(days=day_offset)
            balance_amount = round(random.uniform(-50000, 500000), 2)
            transactions_count = random.randint(0, 10)
            
            daily_balances.append((account_id, balance_date, balance_amount, transactions_count))
            
            if len(daily_balances) % 100000 == 0:
                cursor.executemany("""
                    INSERT INTO daily_account_balances 
                    (account_id, balance_date, balance_amount, transactions_count)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (account_id, balance_date) DO NOTHING
                """, daily_balances)
                conn.commit()
                print(f"   {len(daily_balances)} daily balances created")
                daily_balances = []
    
    if daily_balances:
        cursor.executemany("""
            INSERT INTO daily_account_balances 
            (account_id, balance_date, balance_amount, transactions_count)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (account_id, balance_date) DO NOTHING
        """, daily_balances)
        conn.commit()
    
    print(f"✅ Created daily account balances")
    
    # =======================
    # 7. CREATE FRAUD SCORES
    # =======================
    print("\n⏳ Creating fraud scores...")
    fraud_scores = []
    for account_id in account_ids[:100000]:
        for day_offset in range(365):
            score_date = datetime.now().date() - timedelta(days=day_offset)
            fraud_score = random.randint(0, 100)
            risk_level = 'Critical' if fraud_score > 80 else 'High' if fraud_score > 60 else 'Medium' if fraud_score > 40 else 'Low'
            reasoning = fake.sentence()[:100]
            
            fraud_scores.append((account_id, score_date, fraud_score, risk_level, reasoning))
            
            if len(fraud_scores) % 100000 == 0:
                cursor.executemany("""
                    INSERT INTO fraud_scores 
                    (account_id, score_date, fraud_score, risk_level, reasoning)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (account_id, score_date) DO NOTHING
                """, fraud_scores)
                conn.commit()
                print(f"   {len(fraud_scores)} fraud scores created")
                fraud_scores = []
    
    if fraud_scores:
        cursor.executemany("""
            INSERT INTO fraud_scores 
            (account_id, score_date, fraud_score, risk_level, reasoning)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (account_id, score_date) DO NOTHING
        """, fraud_scores)
        conn.commit()
    
    print(f"✅ Created fraud scores")
    
    # =======================
    # FINAL VERIFICATION
    # =======================
    print("\n" + "=" * 60)
    print("Data Generation Complete! Verifying row counts...")
    print("=" * 60)
    
    tables = [
        'companies', 'regions', 'business_units', 'branches', 'customers',
        'customer_segments', 'account_types', 'accounts', 'account_statuses',
        'transaction_categories', 'transactions', 'daily_account_balances',
        'fraud_scores', 'transaction_flags', 'aml_alerts', 'fee_structures',
        'revenue_by_unit', 'operational_metrics'
    ]
    
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"✅ {table:30s} {count:>10,} rows")
    
    print("\n✅ ALL DATA GENERATED SUCCESSFULLY!")
    print("Ready for Phase 2: SQL Engine Development")

except Exception as e:
    print(f"\n❌ Error during data generation: {e}")
    conn.rollback()

finally:
    cursor.close()
    conn.close()