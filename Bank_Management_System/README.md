# Bank Management System

A Flask and PostgreSQL educational banking demo. It supports account registration, password sign in, a dashboard, simulated deposits, withdrawals, account transfers, and recent transaction history. **This is not a real banking service.** Deposits create demo funds without a payment provider.

## Requirements

- Python 3.10 or newer
- PostgreSQL

## Local setup

From the `Bank_Management_System` directory:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` with your PostgreSQL credentials and a long random `SECRET_KEY`. Create the `bank_db` database first, then run:

```powershell
python database.py
python app.py
```

Open http://127.0.0.1:5000. On macOS or Linux, activate with `source .venv/bin/activate` and copy the example using `cp .env.example .env`.

Run the available unit checks with `python -m unittest discover -s tests` from this directory.

Use either `DATABASE_URL` or the individual `DB_*` variables. `DATABASE_URL` takes precedence. The schema initializer is repeatable and does not delete existing data. Run it again after updating from an older version so the transfer transaction types are enabled.

## Run a fresh GitHub clone on another computer

1. Install Git, Python 3.10 or newer, and PostgreSQL. Create an empty PostgreSQL database named `bank_db` (for example, in pgAdmin). Each computer needs its own database; cloning the repository does not copy database records.
2. In a terminal or VS Code's integrated terminal, clone the repository and enter the app folder:

   ```powershell
   git clone https://github.com/jigyasajazz/postgre-sql-project.git
   cd postgre-sql-project/Bank_Management_System
   ```

3. On Windows PowerShell, create the environment and install dependencies:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

   On macOS or Linux, use `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements.txt`, and `cp .env.example .env`.
4. Edit `.env` with that computer's PostgreSQL password and a private, persistent `SECRET_KEY`. You can generate a key with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Never commit `.env`. If using a hosted database, set `DATABASE_URL` instead of the individual `DB_*` values.
5. Initialize the tables, run the tests, and start the app:

   ```powershell
   .\.venv\Scripts\python.exe database.py
   .\.venv\Scripts\python.exe -m unittest discover -s tests
   .\.venv\Scripts\python.exe app.py
   ```

   On macOS or Linux, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`. Open http://127.0.0.1:5000. To get later code updates, run `git pull` from the cloned repository and rerun `python database.py` if the schema changes.

## Features and behavior

- Registration opens one savings or checking account with a zero balance.
- Passwords are hashed; sessions are signed using `SECRET_KEY`. Forms include CSRF protection.
- Deposits, withdrawals, and transfers accept positive amounts up to two decimal places. Insufficient funds are rejected.
- A transfer locks both account rows in a stable order and updates balances and both transaction records atomically.
- The dashboard lists the 50 most recent transactions.
- Account numbers are generated randomly and checked for uniqueness.

The original registration-only version did not collect passwords. Existing customers from that version have a null `password_hash` and cannot sign in; an administrator must set a password hash for them or create fresh demo accounts. Do not put a plaintext password in the database.

## Deployment notes

### Deploy on Render

The repository includes a root-level `render.yaml` Blueprint that creates a free Flask web service and a free Render PostgreSQL database. It connects them with Render's internal database URL, generates a persistent `SECRET_KEY`, and sets `FLASK_ENV=production`.

1. Confirm that the latest code is on your GitHub `main` branch.
2. Sign in at [Render](https://dashboard.render.com/) with GitHub. Give Render access to `jigyasajazz/postgre-sql-project`.
3. Click **New → Blueprint**, select that repository, and keep the Blueprint path as `render.yaml` and branch as `main`.
4. Review the two proposed resources (`bank-management-demo` and `bank-management-demo-db`). Choose **Deploy Blueprint**.
5. Wait for the database and web service to become live. Open the web service's `https://bank-management-demo.onrender.com` URL shown in its Render dashboard; the exact subdomain may differ if the name is taken.
6. Register two demo users, make a deposit, transfer between accounts, and check both transaction histories. Use the web service's **Logs** tab if startup or database initialization fails.

The start command runs `python database.py` before Gunicorn, so tables are initialized automatically on first startup and after later deploys. It retains existing records. A local `.env` and local PostgreSQL data are not uploaded; the Render database starts empty. Later pushes to `main` trigger redeployment.

**Free-plan limits:** the web service sleeps after inactivity, and Render's free PostgreSQL database expires after 30 days. Upgrade the database or move it to longer-lived hosting before relying on its data. This is an educational demo with simulated funds, not a real banking service.

For a manual Render Web Service setup instead of the Blueprint, set the root directory to `Bank_Management_System`, build command to `pip install -r requirements.txt`, and start command to `python database.py && gunicorn app:app --bind 0.0.0.0:$PORT`. Provide `DATABASE_URL`, a persistent `SECRET_KEY`, and `FLASK_ENV=production` as environment variables. Use the database's **internal URL** when it is in the same Render region as the web service.

Vercel also supports Flask, but it requires a separate reachable PostgreSQL database and its own deployment setup.

## Project files

- `app.py`: routes, validation, authentication, and banking operations
- `database.py`: connection and repeatable schema initialization
- `schema.sql`: PostgreSQL tables, constraints, and indexes
- `templates/`: server rendered pages
- `static/css/style.css`: responsive styles
- `.env.example`: local configuration template
