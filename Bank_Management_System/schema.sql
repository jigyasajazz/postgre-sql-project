-- Bank Management System Database Schema
-- Target Database: PostgreSQL

-- Drop tables in reverse order of foreign key relationships to prevent dependency errors
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS accounts;
DROP TABLE IF EXISTS customers;

-- ============================================================================
-- 1. CUSTOMERS TABLE
-- Stores profile and authentication details for bank customers.
-- ============================================================================
CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20) NOT NULL,
    password_hash VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- 2. ACCOUNTS TABLE
-- Stores bank accounts linked to customers.
-- Each account belongs to a specific customer.
-- ============================================================================
CREATE TABLE accounts (
    id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL,
    account_number VARCHAR(20) UNIQUE NOT NULL,
    account_type VARCHAR(20) NOT NULL DEFAULT 'savings',
    balance NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    -- Foreign Key: Links account to its customer
    CONSTRAINT fk_customer
        FOREIGN KEY (customer_id)
        REFERENCES customers(id)
        ON DELETE CASCADE,

    -- Constraint: Balance must never be negative
    CONSTRAINT chk_account_balance_non_negative
        CHECK (balance >= 0.00),

    -- Constraint: Validate allowed account types
    CONSTRAINT chk_account_type
        CHECK (account_type IN ('savings', 'checking', 'fixed_deposit'))
);

-- ============================================================================
-- 3. TRANSACTIONS TABLE
-- Records all deposits, withdrawals, and transfers for each account.
-- ============================================================================
CREATE TABLE transactions (
    id SERIAL PRIMARY KEY,
    account_id INT NOT NULL,
    transaction_type VARCHAR(20) NOT NULL,
    amount NUMERIC(12, 2) NOT NULL,
    balance_after NUMERIC(12, 2),
    description VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    -- Foreign Key: Links transaction to its account
    CONSTRAINT fk_account
        FOREIGN KEY (account_id)
        REFERENCES accounts(id)
        ON DELETE CASCADE,

    -- Constraint: Amount must always be strictly greater than zero
    CONSTRAINT chk_transaction_amount_positive
        CHECK (amount > 0.00),

    -- Constraint: Validate allowed transaction types
    CONSTRAINT chk_transaction_type
        CHECK (transaction_type IN ('deposit', 'withdrawal', 'transfer'))
);

-- ============================================================================
-- INDEXES FOR PERFORMANCE
-- Improves speed for account lookups and transaction history queries.
-- ============================================================================
CREATE INDEX idx_accounts_customer_id ON accounts(customer_id);
CREATE INDEX idx_transactions_account_id ON transactions(account_id);
CREATE INDEX idx_transactions_created_at ON transactions(created_at DESC);
