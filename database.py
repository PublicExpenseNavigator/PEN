import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path("data/councils.db")

def get_connection():
    DB_PATH.parent.mkdir(exist_ok=True)
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS councils (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE,
            nation TEXT,
            status TEXT DEFAULT 'pending',
            last_processed TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS findings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            council_id INTEGER,
            person_entity TEXT,
            potential_issue TEXT,
            amount_at_risk TEXT,
            confidence TEXT,
            explanation TEXT,
            source TEXT,
            created_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            council_name TEXT,
            first_seen TEXT
        )
    """)
    conn.commit()
    conn.close()

def add_finding(council_id, person, issue, amount, confidence, explanation, source):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO findings 
        (council_id, person_entity, potential_issue, amount_at_risk, confidence, explanation, source, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (council_id, person, issue, amount, confidence, explanation, source, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def record_supplier(name, council_name):
    conn = get_connection()
    c = conn.cursor()
    c.execute("INSERT INTO suppliers (name, council_name, first_seen) VALUES (?, ?, ?)",
              (name, council_name, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_recent_findings(limit=50):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT f.person_entity, f.potential_issue, f.amount_at_risk, f.confidence,
               f.explanation, f.source, c.name, f.created_at
        FROM findings f
        LEFT JOIN councils c ON f.council_id = c.id
        ORDER BY f.id DESC
        LIMIT ?
    """, (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_next_councils(limit=5):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, nation FROM councils WHERE status = 'pending' ORDER BY name LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

def mark_council_processed(council_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE councils SET status = 'processed', last_processed = ? WHERE id = ?",
              (datetime.now().isoformat(), council_id))
    conn.commit()
    conn.close()