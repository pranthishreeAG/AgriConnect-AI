# AgriConnect AI

AgriConnect AI is a Flask application for a farmer-to-market platform. It includes session-based authentication, product listings and bidding, transactions, a demo wallet, rewards balance/history, and agricultural equipment orders.

## Requirements

- Python 3
- MySQL 8.0 or newer

## Local setup (Windows PowerShell)

From the project folder, create a virtual environment and install the packages:

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Create a local .env file from .env.example if you do not already have one:

    if (-not (Test-Path .env)) { Copy-Item .env.example .env }

Set the database connection values and a private SECRET_KEY in .env. Use your own local MySQL credentials. Never commit .env or share its password; .env is ignored by Git.

## Create the database

1. Open schema.sql in MySQL Workbench.
2. Execute the script. It creates agriconnect_db and the project tables.
3. Confirm the database and tables appear in Workbench.

The shared database.py module provides get_db_connection(). Routes should reuse it, use parameterized SQL, and commit or roll back write transactions.

## Run the app

    .\.venv\Scripts\python.exe app.py

The local development server runs at http://127.0.0.1:5000.

## Run tests

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

Route tests use mocked database connections, so they do not require MySQL records. Database-backed integration testing requires a working local MySQL account and seeded records.

## Backend API overview

All API responses use the common JSON format from api_responses.py.

- Authentication: /api/auth/register, /api/auth/login, /api/auth/logout, /api/auth/me
- Products and bidding: /api/products and /api/bids endpoints
- Transactions: /api/transactions endpoints
- Wallet: /api/wallet, /api/wallet/history, /api/wallet/deposit, /api/wallet/pay, /api/wallet/refund
- Rewards: /api/rewards and /api/rewards/history
- Equipment: /api/equipment, /api/equipment/<equipment_id>, /api/equipment/orders

The demo wallet deposit is simulated funding; it does not transfer real money. Rewards redemption and AI/market endpoints require team integration decisions or implementation before they are available.

See docs/API_CONTRACT.md and docs/DATABASE_SCHEMA.md for the shared API and database specifications.
