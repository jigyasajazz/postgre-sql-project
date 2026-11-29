"""PostgreSQL connection and repeatable schema initialization."""
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor

load_dotenv(Path(__file__).with_name(".env"))


def get_db_connection():
    try:
        url = os.getenv("DATABASE_URL")
        if url:
            return psycopg2.connect(url, cursor_factory=RealDictCursor)
        return psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME", "bank_db"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
            cursor_factory=RealDictCursor,
        )
    except psycopg2.OperationalError:
        return None


def init_db():
    conn = get_db_connection()
    if conn is None:
        raise RuntimeError("Could not connect to PostgreSQL. Check DATABASE_URL or DB_* settings.")
    try:
        with conn.cursor() as cursor:
            cursor.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("Database schema is ready.")
