-- ============================================================================
-- DATA COPILOT: FINANCIAL SERVICES DATABASE SCHEMA
-- ============================================================================
-- Purpose: Enterprise-scale financial data for NL->SQL chatbot
-- Scope: 250K customers, 875K accounts, 1M transactions, 3 years (2021-2024)
-- Database: PostgreSQL 14+
-- ============================================================================

-- Drop existing tables (if re-creating)
DROP TABLE IF EXISTS operational_metrics CASCADE;
DROP TABLE IF EXISTS revenue_by_unit CASCADE;
DROP TABLE IF EXISTS fee_structures CASCADE;
DROP TABLE IF EXISTS aml_alerts CASCADE;
DROP TABLE IF EXISTS transaction_flags CASCADE;
DROP TABLE IF EXISTS fraud_scores CASCADE;
DROP TABLE IF EXISTS daily_account_balances CASCADE;
DROP TABLE IF EXISTS transactions CASCADE;
DROP TABLE IF EXISTS transaction_categories CASCADE;
DROP TABLE IF EXISTS account_statuses CASCADE;
DROP TABLE IF EXISTS accounts CASCADE;
DROP TABLE IF EXISTS account_types CASCADE;
DROP TABLE IF EXISTS customer_segments CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS branches CASCADE;
DROP TABLE IF EXISTS business_units CASCADE;
DROP TABLE IF EXISTS regions CASCADE;
DROP TABLE IF EXISTS companies CASCADE;

-- ============================================================================
-- TABLE 1: COMPANIES (Top-level organizational entity)
-- ============================================================================
CREATE TABLE companies (
    company_id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    country VARCHAR(2) NOT NULL,
    founded_date DATE NOT NULL,
    headquarters_location VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO companies (name, country, founded_date, headquarters_location)
VALUES ('Global Bank Inc.', 'US', '2000-01-15', 'New York, NY');

-- ============================================================================
-- TABLE 2: REGIONS (Geographic operating divisions)
-- ============================================================================
CREATE TABLE regions (
    region_id SERIAL PRIMARY KEY,
    company_id INT NOT NULL REFERENCES companies(company_id),
    region_name VARCHAR(255) NOT NULL,
    country_code VARCHAR(2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO regions (company_id, region_name, country_code)
VALUES
    (1, 'North America', 'US'),
    (1, 'EMEA', 'GB'),
    (1, 'APAC', 'SG'),
    (1, 'LATAM', 'BR');

-- ============================================================================
-- TABLE 3: BUSINESS_UNITS (Functional operating divisions)
-- ============================================================================
CREATE TABLE business_units (
    unit_id SERIAL PRIMARY KEY,
    company_id INT NOT NULL REFERENCES companies(company_id),
    unit_name VARCHAR(255) NOT NULL,
    unit_type VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO business_units (company_id, unit_name, unit_type)
VALUES
    (1, 'Retail Banking', 'Operational'),
    (1, 'Corporate Banking', 'Operational'),
    (1, 'Risk Management', 'Support'),
    (1, 'Compliance', 'Support');

-- ============================================================================
-- TABLE 4: BRANCHES (Local operating units)
-- ============================================================================
CREATE TABLE branches (
    branch_id SERIAL PRIMARY KEY,
    region_id INT NOT NULL REFERENCES regions(region_id),
    unit_id INT NOT NULL REFERENCES business_units(unit_id),
    branch_name VARCHAR(255) NOT NULL,
    city VARCHAR(255) NOT NULL,
    address VARCHAR(500),
    manager_name VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for branches
CREATE INDEX idx_branches_region_id ON branches(region_id);
CREATE INDEX idx_branches_unit_id ON branches(unit_id);

-- ============================================================================
-- TABLE 5: CUSTOMERS (Individual customer records with KYC)
-- ============================================================================
CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    company_id INT NOT NULL REFERENCES companies(company_id),
    first_name VARCHAR(255) NOT NULL,
    last_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE,
    phone VARCHAR(20),
    customer_type VARCHAR(50) NOT NULL, -- 'Personal', 'Business', 'Corporate'
    kyc_status VARCHAR(50) NOT NULL, -- 'Verified', 'Pending', 'Rejected'
    kyc_date DATE NOT NULL,
    country VARCHAR(2) NOT NULL,
    signup_date DATE NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for customers
CREATE INDEX idx_customers_kyc_status ON customers(kyc_status);
CREATE INDEX idx_customers_signup_date ON customers(signup_date);
CREATE INDEX idx_customers_customer_type ON customers(customer_type);
CREATE INDEX idx_customers_is_active ON customers(is_active);
CREATE UNIQUE INDEX idx_customers_email ON customers(email);

-- ============================================================================
-- TABLE 6: CUSTOMER_SEGMENTS (Customer segmentation & risk tiers)
-- ============================================================================
CREATE TABLE customer_segments (
    segment_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL UNIQUE REFERENCES customers(customer_id),
    segment_name VARCHAR(100) NOT NULL, -- 'Premium', 'Standard', 'Basic', 'High-Risk'
    risk_tier VARCHAR(50) NOT NULL, -- 'Low', 'Medium', 'High'
    lifetime_value DECIMAL(15,2) NOT NULL,
    segment_date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for customer_segments
CREATE INDEX idx_customer_segments_segment_name ON customer_segments(segment_name);
CREATE INDEX idx_customer_segments_risk_tier ON customer_segments(risk_tier);
CREATE INDEX idx_customer_segments_lifetime_value ON customer_segments(lifetime_value);

-- ============================================================================
-- TABLE 7: ACCOUNT_TYPES (Product catalog - lookup table)
-- ============================================================================
CREATE TABLE account_types (
    account_type_id SERIAL PRIMARY KEY,
    type_name VARCHAR(255) NOT NULL UNIQUE,
    min_balance DECIMAL(15,2) NOT NULL,
    max_balance DECIMAL(15,2),
    interest_rate DECIMAL(5,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO account_types (type_name, min_balance, max_balance, interest_rate)
VALUES
    ('Checking', 0.00, NULL, 0.50),
    ('Savings', 100.00, NULL, 2.50),
    ('Investment', 10000.00, NULL, 5.00),
    ('Credit Card', -50000.00, 0.00, 0.00),
    ('Loan', -500000.00, 0.00, 3.50);

-- ============================================================================
-- TABLE 8: ACCOUNTS (Customer accounts - 1:M with customers)
-- ============================================================================
CREATE TABLE accounts (
    account_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(customer_id),
    account_type_id INT NOT NULL REFERENCES account_types(account_type_id),
    branch_id INT NOT NULL REFERENCES branches(branch_id),
    account_number VARCHAR(20) UNIQUE NOT NULL,
    currency VARCHAR(3) NOT NULL, -- 'USD', 'EUR', 'GBP', etc.
    balance DECIMAL(15,2) NOT NULL,
    status VARCHAR(50) DEFAULT 'Active', -- 'Active', 'Frozen', 'Closed'
    opened_date DATE NOT NULL,
    closed_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for accounts
CREATE INDEX idx_accounts_customer_id ON accounts(customer_id);
CREATE INDEX idx_accounts_account_type_id ON accounts(account_type_id);
CREATE INDEX idx_accounts_branch_id ON accounts(branch_id);
CREATE INDEX idx_accounts_status ON accounts(status);
CREATE INDEX idx_accounts_opened_date ON accounts(opened_date);
CREATE INDEX idx_accounts_balance ON accounts(balance);

-- ============================================================================
-- TABLE 9: ACCOUNT_STATUSES (Audit trail for account status changes)
-- ============================================================================
CREATE TABLE account_statuses (
    status_id SERIAL PRIMARY KEY,
    account_id INT NOT NULL REFERENCES accounts(account_id),
    old_status VARCHAR(50),
    new_status VARCHAR(50) NOT NULL,
    status_change_date DATE NOT NULL,
    reason VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for account_statuses
CREATE INDEX idx_account_statuses_account_id ON account_statuses(account_id);
CREATE INDEX idx_account_statuses_status_change_date ON account_statuses(status_change_date);

-- ============================================================================
-- TABLE 10: TRANSACTION_CATEGORIES (Transaction type taxonomy - lookup)
-- ============================================================================
CREATE TABLE transaction_categories (
    category_id SERIAL PRIMARY KEY,
    category_name VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO transaction_categories (category_name)
VALUES
    ('Deposit'),
    ('Withdrawal'),
    ('Transfer (Internal)'),
    ('Wire Transfer'),
    ('ATM'),
    ('Point of Sale (POS)'),
    ('Check'),
    ('Interest/Fees');

-- ============================================================================
-- TABLE 11: TRANSACTIONS (Individual transactions - THE HEART - 1M rows)
-- ============================================================================
CREATE TABLE transactions (
    transaction_id SERIAL PRIMARY KEY,
    account_id INT NOT NULL REFERENCES accounts(account_id),
    transaction_date DATE NOT NULL,
    transaction_time TIMESTAMP NOT NULL,
    category_id INT NOT NULL REFERENCES transaction_categories(category_id),
    amount DECIMAL(15,2) NOT NULL,
    transaction_type VARCHAR(10) NOT NULL, -- 'Credit', 'Debit'
    description VARCHAR(500),
    merchant_name VARCHAR(255),
    counterparty_acct_id INT REFERENCES accounts(account_id),
    status VARCHAR(50) DEFAULT 'Completed', -- 'Completed', 'Pending', 'Failed', 'Reversed'
    fee_amount DECIMAL(10,2) DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for transactions (CRITICAL for performance)
CREATE INDEX idx_transactions_account_id ON transactions(account_id);
CREATE INDEX idx_transactions_transaction_date ON transactions(transaction_date);
CREATE INDEX idx_transactions_category_id ON transactions(category_id);
CREATE INDEX idx_transactions_status ON transactions(status);
-- Composite index for common queries
CREATE INDEX idx_transactions_account_date ON transactions(account_id, transaction_date);

-- ============================================================================
-- TABLE 12: DAILY_ACCOUNT_BALANCES (Time-series snapshots - 1M+ rows)
-- ============================================================================
CREATE TABLE daily_account_balances (
    balance_id SERIAL PRIMARY KEY,
    account_id INT NOT NULL REFERENCES accounts(account_id),
    balance_date DATE NOT NULL,
    balance_amount DECIMAL(15,2) NOT NULL,
    transactions_count INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(account_id, balance_date)
);

-- Indexes for daily_account_balances
CREATE INDEX idx_daily_account_balances_account_id ON daily_account_balances(account_id);
CREATE INDEX idx_daily_account_balances_balance_date ON daily_account_balances(balance_date);

-- ============================================================================
-- TABLE 13: FRAUD_SCORES (Risk scoring - time-series, daily per account - 1M+ rows)
-- ============================================================================
CREATE TABLE fraud_scores (
    fraud_score_id SERIAL PRIMARY KEY,
    account_id INT NOT NULL REFERENCES accounts(account_id),
    score_date DATE NOT NULL,
    fraud_score INT NOT NULL, -- 0-100
    risk_level VARCHAR(50) NOT NULL, -- 'Low', 'Medium', 'High', 'Critical'
    reasoning VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(account_id, score_date)
);

-- Indexes for fraud_scores
CREATE INDEX idx_fraud_scores_account_id ON fraud_scores(account_id);
CREATE INDEX idx_fraud_scores_score_date ON fraud_scores(score_date);
CREATE INDEX idx_fraud_scores_risk_level ON fraud_scores(risk_level);

-- ============================================================================
-- TABLE 14: TRANSACTION_FLAGS (Audit trail for suspicious transactions)
-- ============================================================================
CREATE TABLE transaction_flags (
    flag_id SERIAL PRIMARY KEY,
    transaction_id INT NOT NULL REFERENCES transactions(transaction_id),
    flag_type VARCHAR(50) NOT NULL, -- 'Unusual_Amount', 'Unusual_Geography', 'Rapid_Transactions', 'Blacklist_Match', 'Other'
    severity VARCHAR(50) NOT NULL, -- 'Low', 'Medium', 'High'
    flagged_date DATE NOT NULL,
    reviewer_name VARCHAR(255),
    resolution VARCHAR(50) DEFAULT 'Pending', -- 'Approved', 'Blocked', 'Escalated', 'Pending'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for transaction_flags
CREATE INDEX idx_transaction_flags_transaction_id ON transaction_flags(transaction_id);
CREATE INDEX idx_transaction_flags_flagged_date ON transaction_flags(flagged_date);
CREATE INDEX idx_transaction_flags_resolution ON transaction_flags(resolution);

-- ============================================================================
-- TABLE 15: AML_ALERTS (Anti-Money Laundering alerts - compliance)
-- ============================================================================
CREATE TABLE aml_alerts (
    alert_id SERIAL PRIMARY KEY,
    account_id INT NOT NULL REFERENCES accounts(account_id),
    alert_type VARCHAR(50) NOT NULL, -- 'Sanctions_Hit', 'Suspicious_Activity', 'Threshold_Breach', 'Politically_Exposed_Person'
    alert_date DATE NOT NULL,
    alert_status VARCHAR(50) DEFAULT 'New', -- 'New', 'Under_Review', 'Resolved', 'Closed'
    investigation_required BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for aml_alerts
CREATE INDEX idx_aml_alerts_account_id ON aml_alerts(account_id);
CREATE INDEX idx_aml_alerts_alert_date ON aml_alerts(alert_date);
CREATE INDEX idx_aml_alerts_alert_status ON aml_alerts(alert_status);

-- ============================================================================
-- TABLE 16: FEE_STRUCTURES (Pricing lookup table)
-- ============================================================================
CREATE TABLE fee_structures (
    fee_id SERIAL PRIMARY KEY,
    account_type_id INT NOT NULL REFERENCES account_types(account_type_id),
    fee_type VARCHAR(100) NOT NULL, -- 'Monthly_Service_Fee', 'Transaction_Fee', 'Overdraft_Fee', 'Wire_Fee', 'ATM_Fee'
    fee_amount DECIMAL(10,2) NOT NULL,
    effective_date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- TABLE 17: REVENUE_BY_UNIT (Daily revenue aggregation)
-- ============================================================================
CREATE TABLE revenue_by_unit (
    revenue_id SERIAL PRIMARY KEY,
    unit_id INT NOT NULL REFERENCES business_units(unit_id),
    region_id INT NOT NULL REFERENCES regions(region_id),
    revenue_date DATE NOT NULL,
    transaction_fee_revenue DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    service_fee_revenue DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    interest_revenue DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    total_revenue DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(unit_id, region_id, revenue_date)
);

-- Indexes for revenue_by_unit
CREATE INDEX idx_revenue_by_unit_unit_id ON revenue_by_unit(unit_id);
CREATE INDEX idx_revenue_by_unit_region_id ON revenue_by_unit(region_id);
CREATE INDEX idx_revenue_by_unit_revenue_date ON revenue_by_unit(revenue_date);

-- ============================================================================
-- TABLE 18: OPERATIONAL_METRICS (Daily KPIs by branch)
-- ============================================================================
CREATE TABLE operational_metrics (
    metric_id SERIAL PRIMARY KEY,
    branch_id INT NOT NULL REFERENCES branches(branch_id),
    metric_date DATE NOT NULL,
    total_accounts_active INT NOT NULL DEFAULT 0,
    total_customers INT NOT NULL DEFAULT 0,
    avg_account_balance DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    daily_transaction_volume INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(branch_id, metric_date)
);

-- Indexes for operational_metrics
CREATE INDEX idx_operational_metrics_branch_id ON operational_metrics(branch_id);
CREATE INDEX idx_operational_metrics_metric_date ON operational_metrics(metric_date);

-- ============================================================================
-- VERIFICATION QUERIES (Run these after creation to verify schema)
-- ============================================================================

-- Verify all tables exist
-- SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;

-- Verify relationships (foreign keys)
-- SELECT constraint_name, table_name FROM information_schema.table_constraints WHERE constraint_type = 'FOREIGN KEY';

-- ============================================================================
-- END OF SCHEMA
-- ============================================================================