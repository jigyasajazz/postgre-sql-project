import os
import re
import random
import string
import psycopg2
from flask import Flask, render_template, request, redirect, url_for, flash
from dotenv import load_dotenv
from database import get_db_connection

# Load environment configuration
load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key-12345")


def generate_unique_account_number(cursor):
    """
    Generates a unique 10-digit bank account number.
    Format: 10 + 8 random digits (e.g., 1072948193).
    Queries the accounts table using a parameterized query to guarantee uniqueness.
    """
    while True:
        # Generates a 10-digit number starting with '10'
        account_number = "10" + "".join(random.choices(string.digits, k=8))
        cursor.execute(
            "SELECT id FROM accounts WHERE account_number = %s;",
            (account_number,)
        )
        if cursor.fetchone() is None:
            return account_number


def validate_registration_data(name, email, phone, account_type):
    """
    Validates input fields for customer registration.
    Returns:
        List of error messages (empty if all fields are valid).
    """
    errors = []

    # 1. Name validation
    if not name or len(name) < 2:
        errors.append("Name is required and must be at least 2 characters long.")
    elif len(name) > 100:
        errors.append("Name must not exceed 100 characters.")

    # 2. Email validation (RFC compliant format)
    email_regex = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    if not email or not re.match(email_regex, email):
        errors.append("A valid email address is required (e.g., user@example.com).")
    elif len(email) > 100:
        errors.append("Email must not exceed 100 characters.")

    # 3. Phone number validation (allows digits, spaces, dashes, optional + prefix)
    phone_digits = re.sub(r"\D", "", phone)
    if not phone or len(phone_digits) < 7 or len(phone_digits) > 15:
        errors.append("Please enter a valid phone number with 7 to 15 digits.")

    # 4. Account type validation
    valid_account_types = ["savings", "checking"]
    if account_type not in valid_account_types:
        errors.append("Please select a valid account type ('savings' or 'checking').")

    return errors


@app.route("/")
def home():
    """Redirect home route to registration page."""
    return redirect(url_for("register"))


@app.route("/register", methods=["GET", "POST"])
def register():
    """
    Handles customer registration and bank account creation:
    1. Validates form inputs.
    2. Checks for existing customer by email to prevent duplicates.
    3. Inserts customer record into PostgreSQL.
    4. Generates a unique 10-digit account number.
    5. Creates account record with balance 0.00 inside a single transaction.
    """
    if request.method == "GET":
        return render_template("register.html", form_data=None, new_account=None)

    # Extract and clean form inputs
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    account_type = request.form.get("account_type", "").strip().lower()

    form_data = {
        "name": name,
        "email": email,
        "phone": phone,
        "account_type": account_type
    }

    # Step 1: Validate input fields
    errors = validate_registration_data(name, email, phone, account_type)
    if errors:
        for error in errors:
            flash(error, "danger")
        return render_template("register.html", form_data=form_data, new_account=None)

    # Step 2: Connect to PostgreSQL database
    conn = get_db_connection()
    if conn is None:
        flash("Unable to connect to the database. Please verify PostgreSQL service and settings.", "danger")
        return render_template("register.html", form_data=form_data, new_account=None)

    cursor = conn.cursor()
    try:
        # Step 3: Prevent duplicate email registration using a parameterized query
        cursor.execute(
            "SELECT id FROM customers WHERE LOWER(email) = LOWER(%s);",
            (email,)
        )
        existing_customer = cursor.fetchone()
        if existing_customer:
            flash(f"A customer with email '{email}' is already registered.", "danger")
            return render_template("register.html", form_data=form_data, new_account=None)

        # Step 4: Insert customer into PostgreSQL using a parameterized query
        cursor.execute(
            """
            INSERT INTO customers (name, email, phone)
            VALUES (%s, %s, %s)
            RETURNING id;
            """,
            (name, email, phone)
        )
        customer_record = cursor.fetchone()
        customer_id = customer_record["id"]

        # Step 5: Generate a unique account number
        account_number = generate_unique_account_number(cursor)

        # Step 6: Create bank account with balance 0.00 using a parameterized query
        cursor.execute(
            """
            INSERT INTO accounts (customer_id, account_number, account_type, balance)
            VALUES (%s, %s, %s, %s)
            RETURNING id, account_number, balance;
            """,
            (customer_id, account_number, account_type, 0.00)
        )
        account_record = cursor.fetchone()

        # Step 7: Commit transaction (both customer & account are saved together)
        conn.commit()

        # Step 8: Show success message and account details
        flash("🎉 Customer registered and bank account opened successfully!", "success")
        new_account = {
            "name": name,
            "email": email,
            "phone": phone,
            "account_type": account_type,
            "account_number": account_record["account_number"],
            "balance": account_record["balance"]
        }
        return render_template("register.html", form_data=None, new_account=new_account)

    except psycopg2.Error as e:
        # Roll back transaction in case of any database error
        conn.rollback()
        flash(f"Database error occurred during registration: {e}", "danger")
        return render_template("register.html", form_data=form_data, new_account=None)

    finally:
        # Always close cursor and connection
        cursor.close()
        conn.close()


if __name__ == "__main__":
    app.run(debug=True)
