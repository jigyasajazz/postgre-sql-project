"""Educational banking demo. Deposits are simulated money."""
import os
import re
import secrets
from decimal import Decimal, InvalidOperation
from functools import wraps

import psycopg2
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from psycopg2.errors import UniqueViolation
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db_connection

if (os.getenv("VERCEL") or os.getenv("FLASK_ENV") == "production") and not os.getenv("SECRET_KEY"):
    raise RuntimeError("Set SECRET_KEY before running in production.")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("FLASK_ENV") == "production" or bool(os.getenv("VERCEL")),
)
MAX_AMOUNT = Decimal("9999999999.99")


@app.context_processor
def csrf_context():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return {"csrf_token": session["csrf_token"]}


@app.before_request
def protect_forms():
    if request.method == "POST" and not secrets.compare_digest(
        session.get("csrf_token", ""), request.form.get("csrf_token", "")
    ):
        abort(400, description="Invalid form token. Refresh the page and try again.")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "customer_id" not in session:
            flash("Please sign in to continue.", "danger")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def money(value):
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError):
        return None
    if not amount.is_finite() or amount <= 0 or amount > MAX_AMOUNT or amount.as_tuple().exponent < -2:
        return None
    return amount.quantize(Decimal("0.01"))


def account_number(cursor):
    for _ in range(20):
        number = "10" + "".join(str(secrets.randbelow(10)) for _ in range(8))
        cursor.execute("SELECT 1 FROM accounts WHERE account_number = %s", (number,))
        if cursor.fetchone() is None:
            return number
    raise RuntimeError("Unable to allocate an account number")


def db_or_message():
    conn = get_db_connection()
    if conn is None:
        flash("Database unavailable. Check its configuration and try again.", "danger")
    return conn


def current_account(cursor):
    cursor.execute("""SELECT a.id, a.account_number, a.account_type, a.balance, c.name, c.email
                      FROM accounts a JOIN customers c ON c.id = a.customer_id
                      WHERE c.id = %s ORDER BY a.id LIMIT 1""", (session["customer_id"],))
    return cursor.fetchone()


@app.route("/")
def home():
    return redirect(url_for("dashboard" if "customer_id" in session else "login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html", form={})
    form = {key: request.form.get(key, "").strip() for key in ("name", "email", "phone", "account_type")}
    form["email"] = form["email"].lower()
    password = request.form.get("password", "")
    if not 2 <= len(form["name"]) <= 100 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", form["email"]) or len(form["email"]) > 100:
        flash("Enter a name (2–100 characters) and a valid email address.", "danger")
    elif not re.fullmatch(r"\+?[\d ()-]+", form["phone"]) or not 7 <= len(re.sub(r"\D", "", form["phone"])) <= 15 or len(form["phone"]) > 20:
        flash("Enter a valid phone number with 7–15 digits.", "danger")
    elif form["account_type"] not in ("savings", "checking"):
        flash("Choose an account type.", "danger")
    elif len(password) < 12 or len(password) > 128:
        flash("Password must contain 12–128 characters.", "danger")
    else:
        conn = db_or_message()
        if conn:
            try:
                with conn.cursor() as cursor:
                    cursor.execute("INSERT INTO customers (name, email, phone, password_hash) VALUES (%s, %s, %s, %s) RETURNING id",
                                   (form["name"], form["email"], form["phone"], generate_password_hash(password)))
                    customer_id = cursor.fetchone()["id"]
                    cursor.execute("INSERT INTO accounts (customer_id, account_number, account_type) VALUES (%s, %s, %s)",
                                   (customer_id, account_number(cursor), form["account_type"]))
                conn.commit()
                session.clear()
                session["customer_id"] = customer_id
                flash("Account opened. Save your account number from the dashboard.", "success")
                return redirect(url_for("dashboard"))
            except UniqueViolation as error:
                conn.rollback()
                if error.diag.constraint_name in ("customers_email_key", "idx_customers_email_lower"):
                    flash("That email is already registered. Please sign in.", "danger")
                else:
                    app.logger.exception("Registration uniqueness conflict")
                    flash("Could not open the account. Please try again.", "danger")
            except psycopg2.Error:
                conn.rollback()
                app.logger.exception("Registration failed")
                flash("Could not open the account. Please try again.", "danger")
            finally:
                conn.close()
    return render_template("register.html", form=form), 400


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
    conn = db_or_message()
    if conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT id, password_hash FROM customers WHERE LOWER(email) = %s",
                               (request.form.get("email", "").strip().lower(),))
                customer = cursor.fetchone()
            if customer and customer["password_hash"] and check_password_hash(customer["password_hash"], request.form.get("password", "")):
                session.clear()
                session["customer_id"] = customer["id"]
                return redirect(url_for("dashboard"))
            flash("Invalid email or password.", "danger")
        except psycopg2.Error:
            app.logger.exception("Login failed")
            flash("Could not sign in. Please try again.", "danger")
        finally:
            conn.close()
    return render_template("login.html"), 400


@app.post("/logout")
@login_required
def logout():
    session.clear()
    flash("Signed out.", "success")
    return redirect(url_for("login"))


@app.get("/dashboard")
@login_required
def dashboard():
    conn = db_or_message()
    if not conn:
        return render_template("dashboard.html", account=None, transactions=[]), 503
    try:
        with conn.cursor() as cursor:
            account = current_account(cursor)
            if account is None:
                session.clear()
                return redirect(url_for("login"))
            cursor.execute("SELECT transaction_type, amount, balance_after, description, created_at FROM transactions WHERE account_id = %s ORDER BY created_at DESC, id DESC LIMIT 50", (account["id"],))
            transactions = cursor.fetchall()
        return render_template("dashboard.html", account=account, transactions=transactions)
    except psycopg2.Error:
        app.logger.exception("Dashboard failed")
        flash("Could not load account details.", "danger")
        return render_template("dashboard.html", account=None, transactions=[]), 503
    finally:
        conn.close()


@app.post("/transaction")
@login_required
def transaction():
    kind = request.form.get("kind")
    amount = money(request.form.get("amount"))
    if kind not in ("deposit", "withdrawal", "transfer") or amount is None:
        flash("Enter a valid amount with at most two decimal places.", "danger")
        return redirect(url_for("dashboard"))
    recipient_number = request.form.get("recipient", "").strip()
    if kind == "transfer" and not re.fullmatch(r"10\d{8}", recipient_number):
        flash("Enter a valid recipient account number.", "danger")
        return redirect(url_for("dashboard"))
    conn = db_or_message()
    if not conn:
        return redirect(url_for("dashboard"))
    try:
        with conn.cursor() as cursor:
            own = current_account(cursor)
            if own is None:
                session.clear()
                return redirect(url_for("login"))
            recipient = None
            if kind == "transfer":
                cursor.execute("SELECT id, account_number FROM accounts WHERE account_number = %s", (recipient_number,))
                recipient = cursor.fetchone()
                if recipient is None or recipient["id"] == own["id"]:
                    flash("Recipient account was not found or is your own account.", "danger")
                    return redirect(url_for("dashboard"))
            ids = sorted([own["id"]] + ([recipient["id"]] if recipient else []))
            cursor.execute("SELECT id, balance FROM accounts WHERE id = ANY(%s) ORDER BY id FOR UPDATE", (ids,))
            balances = {row["id"]: row["balance"] for row in cursor.fetchall()}
            current = balances[own["id"]]
            if kind != "deposit" and current < amount:
                flash("Insufficient funds.", "danger")
                return redirect(url_for("dashboard"))
            new_balance = current + amount if kind == "deposit" else current - amount
            cursor.execute("UPDATE accounts SET balance = %s WHERE id = %s", (new_balance, own["id"]))
            description = "Simulated deposit" if kind == "deposit" else "Withdrawal"
            if recipient:
                description = "Transfer to " + recipient_number
            cursor.execute("INSERT INTO transactions (account_id, transaction_type, amount, balance_after, description) VALUES (%s, %s, %s, %s, %s)",
                           (own["id"], kind if not recipient else "transfer_out", amount, new_balance, description))
            if recipient:
                recipient_balance = balances[recipient["id"]] + amount
                cursor.execute("UPDATE accounts SET balance = %s WHERE id = %s", (recipient_balance, recipient["id"]))
                cursor.execute("INSERT INTO transactions (account_id, transaction_type, amount, balance_after, description) VALUES (%s, %s, %s, %s, %s)",
                               (recipient["id"], "transfer_in", amount, recipient_balance, "Transfer from " + own["account_number"]))
        conn.commit()
        flash("Transaction completed.", "success")
    except psycopg2.Error:
        conn.rollback()
        app.logger.exception("Transaction failed")
        flash("Transaction could not be completed. Check the amount and try again.", "danger")
    finally:
        conn.close()
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
