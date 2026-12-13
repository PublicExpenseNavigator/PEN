import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path("data/councils.db")

def init_db():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS councils (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE,
            nation TEXT,
            last_processed TEXT,
            status TEXT DEFAULT 'pending'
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
            short_explanation TEXT,
            source_url TEXT,
            date_found TEXT,
            FOREIGN KEY (council_id) REFERENCES councils(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS supplier_history (
            supplier_name TEXT,
            council_name TEXT,
            date_seen TEXT,
            PRIMARY KEY (supplier_name, council_name)
        )
    """)

    conn.commit()
    conn.close()
    print("Database ready.")

def add_finding(council_id, person, issue, amount, confidence, explanation, source):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO findings 
        (council_id, person_entity, potential_issue, amount_at_risk, confidence, short_explanation, source_url, date_found)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (council_id, person, issue, amount, confidence, explanation, source, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def record_supplier(supplier_name, council_name):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT OR IGNORE INTO supplier_history (supplier_name, council_name, date_seen)
        VALUES (?, ?, ?)
    """, (supplier_name, council_name, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_next_councils(limit=5):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT id, name, nation FROM councils 
        WHERE status = 'pending' 
        ORDER BY id LIMIT ?
    """, (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

def mark_council_processed(council_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        UPDATE councils SET status = 'processed', last_processed = ? WHERE id = ?
    """, (datetime.now().isoformat(), council_id))
    conn.commit()
    conn.close()

def get_recent_findings(limit=100):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT f.person_entity, f.potential_issue, f.amount_at_risk, f.confidence,
               f.short_explanation, f.source_url, c.name
        FROM findings f
        JOIN councils c ON f.council_id = c.id
        ORDER BY f.date_found DESC
        LIMIT ?
    """, (limit,))
    rows = c.fetchall()
    conn.close()
    return rows