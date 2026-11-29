import os
import sys
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Database configuration loaded from environment variables
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "bank_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")


def get_db_connection():
    """
    Establishes and returns a connection to the PostgreSQL database.
    Returns:
        psycopg2.extensions.connection object if successful, None otherwise.
    """
    # Check if the database password was provided in the .env file
    if DB_PASSWORD is None:
        print("[ERROR] 'DB_PASSWORD' is not set.")
        print("Please create a .env file and set DB_PASSWORD=your_password")
        return None

    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            cursor_factory=RealDictCursor
        )
        return conn

    except psycopg2.OperationalError as e:
        print(f"[DATABASE ERROR] Could not connect to PostgreSQL server: {e}")
        return None
    except psycopg2.Error as e:
        print(f"[DATABASE ERROR] An unexpected database error occurred: {e}")
        return None
    except Exception as e:
        print(f"[SYSTEM ERROR] An unexpected error occurred: {e}")
        return None


def test_connection():
    """
    Tests the PostgreSQL database connection and prints server version details.
    """
    print("Testing connection to PostgreSQL...")
    print(f"Connecting to: Host={DB_HOST}, Port={DB_PORT}, Database={DB_NAME}, User={DB_USER}")

    conn = get_db_connection()
    if conn is None:
        print(" Connection FAILED. Check your PostgreSQL credentials and server status.")
        return False

    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT version();")
            db_version = cursor.fetchone()
            print(" Connection SUCCESSFUL!")
            print(f"PostgreSQL Version: {db_version['version']}")
        return True

    except psycopg2.Error as e:
        print(f" Query execution failed: {e}")
        return False
    finally:
        conn.close()


def init_db():
    """
    Executes schema.sql to initialize all database tables (customers, accounts, transactions).
    """
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")

    if not os.path.exists(schema_path):
        print(f"[ERROR] Schema file not found at: {schema_path}")
        return False

    conn = get_db_connection()
    if conn is None:
        print("[ERROR] Cannot initialize database without a valid connection.")
        return False

    try:
        with conn.cursor() as cursor:
            with open(schema_path, "r", encoding="utf-8") as f:
                schema_sql = f.read()
                cursor.execute(schema_sql)
            conn.commit()
            print(" Database tables initialized successfully from schema.sql.")
            return True

    except psycopg2.Error as e:
        conn.rollback()
        print(f"[DATABASE ERROR] Failed to initialize tables: {e}")
        return False
    finally:
        conn.close()


if __name__ == "__main__":
    # When executed directly (python database.py), test the connection
    print("=" * 60)
    print("       BANK MANAGEMENT SYSTEM - DATABASE CONNECTION TEST       ")
    print("=" * 60)

    is_connected = test_connection()

    if is_connected:
        print("\nWould you like to run schema.sql to create database tables?")
        print("Run `python -c 'import database; database.init_db()' to create tables.")
    else:
        print("\nTroubleshooting Tips:")
        print("1. Ensure PostgreSQL service is running on your machine.")
        print("2. Ensure a database named 'bank_db' has been created in PostgreSQL.")
        print("3. Verify that your .env file exists and contains the correct DB_PASSWORD.")
        print("   Example in .env:")
        print("   DB_PASSWORD=your_actual_postgres_password")
    print("=" * 60)
