import psycopg
import os
import json
from dotenv import load_dotenv
from faker import Faker
from datetime import datetime, timedelta
import random
import time

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("[ERROR] Database URL not found in .env")
    exit(1)

fake = Faker()
BATCH_SIZE = 1  # Changed from 1000 to 1 for debugging
CHECKPOINT_FILE = "data_generation_checkpoint.json"
MAX_RETRIES = 3
RETRY_DELAY = 5

def load_checkpoint():
    """Load checkpoint to resume from last point"""
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, 'r') as f:
            return json.load(f)
    return {
        "stage": "start",
        "customers_created": 0,
        "accounts_created": 0,
        "transactions_created": 0,
        "fraud_scores_created": 0
    }

def save_checkpoint(checkpoint):
    """Save progress to checkpoint file"""
    with open(CHECKPOINT_FILE, 'w') as f:
        json.dump(checkpoint, f)
    print(f"[SAVED] Checkpoint saved: {checkpoint['stage']}")

def connect_with_retry():
    """Connect to database with exponential backoff retry"""
    for attempt in range(MAX_RETRIES):
        try:
            conn = psycopg.connect(DATABASE_URL)
            print(f"[SUCCESS] Connected to database (attempt {attempt + 1})")
            return conn
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                wait_time = RETRY_DELAY * (2 ** attempt)
                print(f"[WARNING] Connection failed: {str(e)[:50]}... Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                raise

print("=" * 60)
print("QueryFlow Data Generation Started (Resilient Mode)")
print("=" * 60)

try:
    checkpoint = load_checkpoint()
    print(f"\n[INFO] Resuming from stage: {checkpoint['stage']}")
    
    conn = connect_with_retry()
    cursor = conn.cursor()
    
    # ==================== STAGE 1: CLEANUP ====================
    if checkpoint['stage'] == "start":
        print("\n[PROCESSING] Stage 1: Cleaning up partial data...")
        tables_to_clean = [
            "operational_metrics", "revenue_by_unit", "fee_structures", "aml_alerts",
            "transaction_flags", "fraud_scores", "daily_account_balances",
            "transactions", "account_statuses", "accounts",
            "customer_segments", "customers", "branches", "business_units", "regions"
        ]
        
        for table in tables_to_clean:
            try:
                cursor.execute(f"DELETE FROM {table}")
            except:
                pass
        conn.commit()
        print("[SUCCESS] Cleanup complete")
        checkpoint['stage'] = "lookup_tables"
        save_checkpoint(checkpoint)
    
    # ==================== STAGE 2: SEED LOOKUPS ====================
    if checkpoint['stage'] == "lookup_tables":
        print("\n[PROCESSING] Stage 2: Seeding lookup tables...")
        
        cursor.execute("DELETE FROM account_types")
        cursor.executemany(
            "INSERT INTO account_types (type_name, min_balance, max_balance, interest_rate) VALUES (%s, %s, %s, %s)",
            [("Checking", 0, None, 0.50), ("Savings", 100, None, 2.50), ("Investment", 10000, None, 5.00), ("Credit Card", -50000, 0, 0), ("Loan", -500000, 0, 3.50)]
        )
        
        cursor.execute("DELETE FROM transaction_categories")
        cursor.executemany(
            "INSERT INTO transaction_categories (category_name) VALUES (%s)",
            [("Deposit",), ("Withdrawal",), ("Transfer (Internal)",), ("Wire Transfer",), ("ATM",), ("Point of Sale (POS)",), ("Check",), ("Interest/Fees",)]
        )
        conn.commit()
        print("[SUCCESS] Lookup tables seeded")
        checkpoint['stage'] = "reference_data"
        save_checkpoint(checkpoint)
    
    # ==================== STAGE 3: REFERENCE DATA ====================
    if checkpoint['stage'] == "reference_data":
        print("\n[PROCESSING] Stage 3: Creating reference data...")
        
        cursor.execute("SELECT company_id FROM companies LIMIT 1")
        result = cursor.fetchone()
        company_id = result[0] if result else 1
        
        cursor.execute("DELETE FROM regions")
        cursor.executemany(
            "INSERT INTO regions (company_id, region_name, country_code) VALUES (%s, %s, %s)",
            [(company_id, "North America", "US"), (company_id, "EMEA", "GB"), (company_id, "APAC", "SG"), (company_id, "LATAM", "BR")]
        )
        
        cursor.execute("DELETE FROM business_units")
        cursor.executemany(
            "INSERT INTO business_units (company_id, unit_name, unit_type) VALUES (%s, %s, %s)",
            [(company_id, "Retail Banking", "Operational"), (company_id, "Corporate Banking", "Operational"), (company_id, "Risk Management", "Support"), (company_id, "Compliance", "Support")]
        )
        conn.commit()
        
        cursor.execute("SELECT region_id FROM regions")
        region_ids = [r[0] for r in cursor.fetchall()]
        cursor.execute("SELECT unit_id FROM business_units")
        unit_ids = [u[0] for u in cursor.fetchall()]
        
        print("[PROCESSING] Creating 50 branches...")
        cursor.executemany(
            "INSERT INTO branches (region_id, unit_id, branch_name, city, address, manager_name) VALUES (%s, %s, %s, %s, %s, %s)",
            [(random.choice(region_ids), random.choice(unit_ids), f"Branch {i+1}", fake.city(), fake.address(), fake.name()) for i in range(50)]
        )
        conn.commit()
        print("[SUCCESS] Reference data created")
        checkpoint['stage'] = "customers"
        save_checkpoint(checkpoint)
    
    # ==================== STAGE 4: CUSTOMERS ====================
    if checkpoint['stage'] == "customers":
        print(f"\n[PROCESSING] Stage 4: Creating 250,000 customers...")
        print(f"   (Resuming from customer {checkpoint['customers_created']})")
        
        cursor.execute("SELECT company_id FROM companies LIMIT 1")
        company_id = cursor.fetchone()[0]
        
        customers = []
        for i in range(checkpoint['customers_created'], 250000):
            customers.append((
                company_id, fake.first_name(), fake.last_name(), f"user{i}@bank.example.com", 
                fake.phone_number()[:20], random.choice(["Personal", "Business", "Corporate"]),
                random.choice(["Verified", "Pending", "Rejected"]), fake.date_between(start_date="-5y"),
                random.choice(["US", "CA", "GB", "DE", "BR"]), fake.date_between(start_date="-5y"), random.choice([True, False])
            ))
            
            if len(customers) >= BATCH_SIZE:
                cursor.executemany(
                    "INSERT INTO customers (company_id, first_name, last_name, email, phone, customer_type, kyc_status, kyc_date, country, signup_date, is_active) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    customers
                )
                conn.commit()
                checkpoint['customers_created'] += len(customers)
                print(f"   [SUCCESS] {checkpoint['customers_created']}/250000 customers")
                customers = []
                save_checkpoint(checkpoint)
            
            if (i + 1) % 50000 == 0:
                print(f"   {((i+1)/250000)*100:.0f}% ({i+1}/250000)")
        
        if customers:
            cursor.executemany(
                "INSERT INTO customers (company_id, first_name, last_name, email, phone, customer_type, kyc_status, kyc_date, country, signup_date, is_active) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                customers
            )
            conn.commit()
            checkpoint['customers_created'] = 250000
        
        print("[SUCCESS] Created 250,000 customers")
        checkpoint['stage'] = "segments"
        save_checkpoint(checkpoint)
    
    # ==================== STAGE 5: SEGMENTS ====================
    if checkpoint['stage'] == "segments":
        print("\n[PROCESSING] Stage 5: Creating customer segments...")
        
        cursor.execute("SELECT customer_id FROM customers")
        customer_ids = [row[0] for row in cursor.fetchall()]
        
        segments = []
        for customer_id in customer_ids:
            segments.append((
                customer_id, random.choice(["Premium", "Standard", "Basic", "High-Risk"]),
                random.choice(["Low", "Medium", "High"]), round(random.uniform(1000, 1000000), 2),
                datetime.now().date()
            ))
            if len(segments) >= BATCH_SIZE:
                cursor.executemany(
                    "INSERT INTO customer_segments (customer_id, segment_name, risk_tier, lifetime_value, segment_date) VALUES (%s, %s, %s, %s, %s)",
                    segments
                )
                conn.commit()
                segments = []
        
        if segments:
            cursor.executemany(
                "INSERT INTO customer_segments (customer_id, segment_name, risk_tier, lifetime_value, segment_date) VALUES (%s, %s, %s, %s, %s)",
                segments
            )
            conn.commit()
        
        print("[SUCCESS] Created 250,000 customer segments")
        checkpoint['stage'] = "accounts"
        save_checkpoint(checkpoint)
    
    # ==================== STAGE 6: ACCOUNTS ====================
    if checkpoint['stage'] == "accounts":
        print(f"\n[PROCESSING] Stage 6: Creating 875,000 accounts...")
        print(f"   (Resuming from account {checkpoint['accounts_created']})")
        
        cursor.execute("SELECT customer_id FROM customers")
        customer_ids = [row[0] for row in cursor.fetchall()]
        cursor.execute("SELECT account_type_id FROM account_types")
        account_type_ids = [a[0] for a in cursor.fetchall()]
        cursor.execute("SELECT branch_id FROM branches")
        branch_ids = [b[0] for b in cursor.fetchall()]
        
        accounts = []
        for customer_id in customer_ids:
            for _ in range(random.randint(3, 4)):
                opened_date = fake.date_between(start_date="-5y")
                accounts.append((
                    customer_id, random.choice(account_type_ids), random.choice(branch_ids),
                    fake.bban(), random.choice(["USD", "EUR", "GBP", "CAD", "BRL"]),
                    round(random.uniform(100, 1000000), 2), random.choice(["Active", "Frozen", "Closed"]),
                    opened_date, None
                ))
                
                if len(accounts) >= BATCH_SIZE:
                    cursor.executemany(
                        "INSERT INTO accounts (customer_id, account_type_id, branch_id, account_number, currency, balance, status, opened_date, closed_date) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                        accounts
                    )
                    conn.commit()
                    checkpoint['accounts_created'] += len(accounts)
                    print(f"   [SUCCESS] {checkpoint['accounts_created']} accounts")
                    accounts = []
                    save_checkpoint(checkpoint)
        
        if accounts:
            cursor.executemany(
                "INSERT INTO accounts (customer_id, account_type_id, branch_id, account_number, currency, balance, status, opened_date, closed_date) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                accounts
            )
            conn.commit()
            checkpoint['accounts_created'] = 875000
        
        print(f"[SUCCESS] Created {checkpoint['accounts_created']} accounts")
        checkpoint['stage'] = "transactions"
        save_checkpoint(checkpoint)
    
    # ==================== STAGE 7: TRANSACTIONS ====================
    if checkpoint['stage'] == "transactions":
        print(f"\n[PROCESSING] Stage 7: Creating transactions...")
        print(f"   (Resuming from transaction {checkpoint['transactions_created']})")
        
        cursor.execute("SELECT account_id FROM accounts")
        account_ids = [row[0] for row in cursor.fetchall()]
        cursor.execute("SELECT category_id FROM transaction_categories")
        category_ids = [c[0] for c in cursor.fetchall()]
        
        transactions = []
        for account_id in account_ids:
            for _ in range(random.randint(5, 20)):
                trans_date = fake.date_between(start_date="-2y")
                trans_time = datetime.combine(trans_date, fake.time_object())
                transactions.append((
                    account_id, trans_date, trans_time, random.choice(category_ids),
                    round(random.uniform(10, 50000), 2), random.choice(["Credit", "Debit"]),
                    fake.sentence(), fake.company(), None, random.choice(["Completed", "Pending", "Failed"]),
                    round(random.uniform(0, 100), 2)
                ))
                
                if len(transactions) >= BATCH_SIZE:
                    cursor.executemany(
                        "INSERT INTO transactions (account_id, transaction_date, transaction_time, category_id, amount, transaction_type, description, merchant_name, counterparty_acct_id, status, fee_amount) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                        transactions
                    )
                    conn.commit()
                    checkpoint['transactions_created'] += len(transactions)
                    print(f"   [SUCCESS] {checkpoint['transactions_created']} transactions")
                    transactions = []
                    save_checkpoint(checkpoint)
        
        if transactions:
            cursor.executemany(
                "INSERT INTO transactions (account_id, transaction_date, transaction_time, category_id, amount, transaction_type, description, merchant_name, counterparty_acct_id, status, fee_amount) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                transactions
            )
            conn.commit()
        
        print(f"[SUCCESS] Created {checkpoint['transactions_created']} transactions")
        checkpoint['stage'] = "fraud_scores"
        save_checkpoint(checkpoint)
    
    # ==================== STAGE 8: FRAUD SCORES ====================
    if checkpoint['stage'] == "fraud_scores":
        print(f"\n[PROCESSING] Stage 8: Creating fraud scores...")
        print(f"   (Resuming from fraud score {checkpoint['fraud_scores_created']})")

        # Use a more efficient approach - get accounts in batches using OFFSET
        batch_size = 1  # Single record at a time due to network latency
        offset = checkpoint['fraud_scores_created']

        while True:
            print(f"   [DEBUG] Starting batch with offset {offset}")
            # Get next batch of accounts (simplified query since fraud_scores is empty)
            cursor.execute("""
                SELECT account_id FROM accounts
                ORDER BY account_id
                LIMIT %s OFFSET %s
            """, (batch_size, offset))

            account_ids = [row[0] for row in cursor.fetchall()]
            print(f"   [DEBUG] Retrieved {len(account_ids)} account IDs")

            if not account_ids:
                print("   No more accounts to process")
                break

            print(f"   Processing accounts {account_ids[0]} to {account_ids[-1]} ({len(account_ids)} accounts)")

            # Generate fraud scores for this batch
            fraud_scores = []
            for account_id in account_ids:
                fraud_scores.append((
                    account_id,
                    datetime.now().date(),
                    random.randint(0, 100),
                    random.choice(["Low", "Medium", "High", "Critical"]),
                    fake.sentence()
                ))

            print(f"   [DEBUG] Generated {len(fraud_scores)} fraud scores, now inserting...")

            # Insert the batch (single record at a time due to network latency)
            try:
                for fraud_score in fraud_scores:
                    cursor.execute(
                        "INSERT INTO fraud_scores (account_id, score_date, fraud_score, risk_level, reasoning) VALUES (%s, %s, %s, %s, %s)",
                        fraud_score
                    )
                conn.commit()
                print(f"   [DEBUG] Insert committed successfully")

                checkpoint['fraud_scores_created'] += len(fraud_scores)
                print(f"   [SUCCESS] {checkpoint['fraud_scores_created']} total fraud scores created")
                save_checkpoint(checkpoint)

            except Exception as e:
                print(f"   [ERROR] Failed to insert batch: {e}")
                conn.rollback()
                break

            # Move to next batch
            offset += batch_size

            # If we got fewer than batch_size, we're done
            if len(account_ids) < batch_size:
                break

        print(f"[SUCCESS] Created {checkpoint['fraud_scores_created']} fraud scores")
        checkpoint['stage'] = "complete"
        save_checkpoint(checkpoint)
    
    print("\n" + "=" * 60)
    print("[SUCCESS] Data generation completed successfully!")
    print("=" * 60)
    
    cursor.close()
    conn.close()
    
    # Clean up checkpoint
    os.remove(CHECKPOINT_FILE)
    print("[CLEANUP] Checkpoint file cleaned up")

except Exception as e:
    print(f"\n[ERROR] Error at stage '{checkpoint['stage']}': {e}")
    print(f"[SAVED] Progress saved to checkpoint. Restart script to resume!")
    try:
        conn.rollback()
    except:
        pass
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass