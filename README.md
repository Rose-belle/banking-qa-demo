# Banking API QA Demo

A real-world API test suite simulating the kind of quality assurance work done at a fintech company.

## The Problem

Banking APIs handle real money. Bugs don't just break software — they cause:
- Customers losing funds (negative balance bug)
- Regulatory fines (missing audit fields)
- Security breaches (frozen accounts becoming accessible)
- Transaction failures (slow API under load)

This test suite catches all of these automatically.

## What's Being Tested

### Data Integrity
- Every account has required fields
- No negative balances exist
- All balances are numeric — never strings or null
- Only supported currencies are used

### Business Logic
- Frozen accounts have correct status
- Active account filter returns only active accounts
- Transactions only reference valid accounts

### Transaction Integrity
- Every transaction has full audit fields
- No zero or negative transaction amounts
- Only valid transaction statuses exist

### Data Privacy
- User accounts are isolated from each other
- Non-existent accounts return 404 — not empty data

### Performance
- Accounts API responds within 500ms
- Single account lookup responds within 200ms
- Transaction history responds within 500ms

## Tech Stack
- Python + Pytest
- Requests
- json-server (mock banking API)

## How to Run

### Start the mock API
```bash
json-server --watch db.json --port 3001
```

### Install dependencies
```bash
pip install -r requirements.txt
```

### Run tests
```bash
pytest tests/ -v
```

## Bug Detection Demo

The test suite catches real bugs instantly. Try introducing these into `db.json`:
- Set any account balance to a negative number
- Change a currency to an unsupported code like "XYZ"
- Change a frozen account status to "active"

Run the tests — they will fail immediately, exactly as they would in a real CI/CD pipeline.