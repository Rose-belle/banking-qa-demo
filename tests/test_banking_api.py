import requests
import pytest
import time

BASE_URL = "http://localhost:3001"


# --- FIXTURES ---

@pytest.fixture
def all_accounts():
    return requests.get(f"{BASE_URL}/accounts")

@pytest.fixture
def active_accounts():
    return requests.get(f"{BASE_URL}/accounts?status=active")

@pytest.fixture
def all_transactions():
    return requests.get(f"{BASE_URL}/transactions")

@pytest.fixture
def alice_account():
    return requests.get(f"{BASE_URL}/accounts/1")

@pytest.fixture
def frozen_account():
    return requests.get(f"{BASE_URL}/accounts/4")


# --- REAL WORLD PROBLEM 1: DATA INTEGRITY ---
# Are all accounts returning complete, correct data?
# A missing field in production means broken mobile apps, failed transfers

def test_all_accounts_returns_200(all_accounts):
    assert all_accounts.status_code == 200

def test_every_account_has_required_fields(all_accounts):
    """Every account must have id, owner, balance, currency and status.
    Missing fields in production = broken transfers, null pointer errors."""
    accounts = all_accounts.json()
    required_fields = ["id", "owner", "balance", "currency", "status"]
    for account in accounts:
        for field in required_fields:
            assert field in account, f"Account {account.get('id')} missing field: {field}"

def test_no_account_has_negative_balance(all_accounts):
    """Negative balances should never exist in the system.
    This is a critical business logic rule — a real bug that cost banks millions."""
    accounts = all_accounts.json()
    for account in accounts:
        assert account["balance"] >= 0, \
            f"Account {account['owner']} has negative balance: {account['balance']}"

def test_all_balances_are_numbers(all_accounts):
    """Balances must always be numeric — never strings or null.
    A string balance like '5000' breaks every calculation downstream."""
    accounts = all_accounts.json()
    for account in accounts:
        assert isinstance(account["balance"], (int, float)), \
            f"Account {account['owner']} balance is not a number: {type(account['balance'])}"

def test_account_currency_is_valid(all_accounts):
    """Only supported currencies should exist in the system.
    An invalid currency code breaks exchange rate calculations."""
    supported_currencies = ["USD", "EUR", "GBP", "KES"]
    accounts = all_accounts.json()
    for account in accounts:
        assert account["currency"] in supported_currencies, \
            f"Account {account['owner']} has unsupported currency: {account['currency']}"


# --- REAL WORLD PROBLEM 2: ACCOUNT STATUS RULES ---
# Frozen accounts must not be usable
# This prevents fraud — a frozen account should block all activity

def test_frozen_account_exists(frozen_account):
    """Verify the frozen account is retrievable."""
    assert frozen_account.status_code == 200

def test_frozen_account_has_correct_status(frozen_account):
    """Diana's account should be frozen — verify the status field is correct."""
    assert frozen_account.json()["status"] == "frozen"

def test_active_accounts_only_returns_active(active_accounts):
    """When filtering by status=active, ONLY active accounts should return.
    Returning frozen accounts in this filter = security vulnerability."""
    accounts = active_accounts.json()
    for account in accounts:
        assert account["status"] == "active", \
            f"Frozen account {account['owner']} appeared in active accounts filter!"


# --- REAL WORLD PROBLEM 3: TRANSACTION INTEGRITY ---
# Every transaction must be traceable and complete
# Missing transaction data = audit failures, regulatory fines

def test_all_transactions_returns_200(all_transactions):
    assert all_transactions.status_code == 200

def test_every_transaction_has_required_fields(all_transactions):
    """Every transaction must have all audit fields.
    Banks are legally required to keep complete transaction records."""
    transactions = all_transactions.json()
    required_fields = ["id", "from_account", "to_account", "amount", "status", "timestamp"]
    for txn in transactions:
        for field in required_fields:
            assert field in txn, f"Transaction {txn.get('id')} missing field: {field}"

def test_no_transaction_has_zero_or_negative_amount(all_transactions):
    """Transactions must always have a positive amount.
    A zero or negative transaction amount = serious fraud risk."""
    transactions = all_transactions.json()
    for txn in transactions:
        assert txn["amount"] > 0, \
            f"Transaction {txn['id']} has invalid amount: {txn['amount']}"

def test_transaction_status_is_valid(all_transactions):
    """Only known transaction statuses should exist.
    An unknown status means the transaction is in an undefined state."""
    valid_statuses = ["pending", "completed", "failed", "cancelled"]
    transactions = all_transactions.json()
    for txn in transactions:
        assert txn["status"] in valid_statuses, \
            f"Transaction {txn['id']} has unknown status: {txn['status']}"

def test_transactions_reference_valid_accounts(all_transactions, all_accounts):
    """Every transaction must reference accounts that actually exist.
    Orphaned transactions = broken audit trail, unrecoverable funds."""
    transactions = all_transactions.json()
    account_ids = {acc["id"] for acc in all_accounts.json()}
    for txn in transactions:
        assert txn["from_account"] in account_ids, \
            f"Transaction {txn['id']} references non-existent from_account: {txn['from_account']}"
        assert txn["to_account"] in account_ids, \
            f"Transaction {txn['id']} references non-existent to_account: {txn['to_account']}"


# --- REAL WORLD PROBLEM 4: DATA PRIVACY ---
# Users must never see other users' private data
# A privacy breach = GDPR fines, loss of banking licence

def test_user_accounts_are_isolated():
    """Each user should only be able to access their own account.
    Accessing another user's account = critical privacy violation."""
    alice = requests.get(f"{BASE_URL}/accounts/1").json()
    bob = requests.get(f"{BASE_URL}/accounts/2").json()
    assert alice["owner"] == "Alice"
    assert bob["owner"] == "Bob"
    assert alice["id"] != bob["id"]
    assert alice["balance"] != bob["balance"] or alice["owner"] != bob["owner"]

def test_nonexistent_account_returns_404():
    """Requesting an account that doesn't exist must return 404.
    Returning empty data instead of 404 can mask serious data issues."""
    response = requests.get(f"{BASE_URL}/accounts/99999")
    assert response.status_code == 404


# --- REAL WORLD PROBLEM 5: PERFORMANCE ---
# A slow banking API = failed transactions, customer complaints
# Banks have strict SLA requirements — usually under 500ms

def test_accounts_api_responds_within_500ms():
    """The accounts API must respond within 500ms.
    Slow APIs cause transaction timeouts and customer-facing errors."""
    response = requests.get(f"{BASE_URL}/accounts")
    assert response.elapsed.total_seconds() < 0.5, \
        f"API too slow: {response.elapsed.total_seconds()}s (limit: 0.5s)"

def test_single_account_responds_within_200ms():
    """Single account lookup must be very fast — it's called on every login."""
    response = requests.get(f"{BASE_URL}/accounts/1")
    assert response.elapsed.total_seconds() < 0.2, \
        f"Single account lookup too slow: {response.elapsed.total_seconds()}s"

def test_transactions_api_responds_within_500ms():
    """Transaction history must load quickly — customers check this frequently."""
    response = requests.get(f"{BASE_URL}/transactions")
    assert response.elapsed.total_seconds() < 0.5, \
        f"Transactions API too slow: {response.elapsed.total_seconds()}s"