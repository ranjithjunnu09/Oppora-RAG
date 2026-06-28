import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()


# =====================================================
# CONNECTION
# =====================================================

def get_connection():
    return psycopg2.connect(
        host=os.getenv("PG_HOST", "localhost"),
        port=os.getenv("PG_PORT", 5432),
        database=os.getenv("PG_DATABASE", "Oppora_db"),
        user=os.getenv("PG_USER", "postgres"),
        password=os.getenv("PG_PASSWORD")
    )


# =====================================================
# AUTH — REGISTER
# =====================================================

def register_user(username: str, password: str) -> tuple[bool, str]:
    """
    Register a new user.
    Returns (True, "success") or (False, "error message").
    """
    conn = None
    cur  = None
    try:
        conn = get_connection()
        cur  = conn.cursor()

        # Check if username already exists
        cur.execute(
            "SELECT id FROM users WHERE username = %s",
            (username.strip().lower(),)
        )
        if cur.fetchone():
            return False, "Username already exists. Please choose another."

        cur.execute(
            "INSERT INTO users (username, password) VALUES (%s, %s)",
            (username.strip().lower(), password)
        )
        conn.commit()
        return True, "success"

    except Exception as e:
        return False, str(e)

    finally:
        if cur:  cur.close()
        if conn: conn.close()


# =====================================================
# AUTH — LOGIN
# =====================================================

def login_user(username: str, password: str) -> tuple[bool, str]:
    """
    Validate login credentials.
    Returns (True, "success") or (False, "error message").
    """
    conn = None
    cur  = None
    try:
        conn = get_connection()
        cur  = conn.cursor()

        cur.execute(
            "SELECT password FROM users WHERE username = %s",
            (username.strip().lower(),)
        )
        row = cur.fetchone()

        if not row:
            return False, "Username not found."

        if row[0] != password:
            return False, "Incorrect password."

        return True, "success"

    except Exception as e:
        return False, str(e)

    finally:
        if cur:  cur.close()
        if conn: conn.close()


# =====================================================
# LOG — INSERT GENERATION
# =====================================================

def log_generation(
    username: str,
    query: str,
    generated_email: str,
    email_type: str,
    industry: str,
    tone: str
) -> None:
    """
    Insert one email generation log row into email_logs.
    Captures: username, query, generated_email, email_type, industry, tone, created_at
    """
    conn = None
    cur  = None
    try:
        conn = get_connection()
        cur  = conn.cursor()

        cur.execute(
            """
            INSERT INTO email_logs (username, query, generated_email, email_type, industry, tone)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (username, query, generated_email, email_type, industry, tone)
        )
        conn.commit()

    except Exception as e:
        print(f"[DB LOG ERROR] {e}")

    finally:
        if cur:  cur.close()
        if conn: conn.close()