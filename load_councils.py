import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path("data/councils.db")

def load_councils():
    url = "https://raw.githubusercontent.com/mysociety/uk_local_authority_names_and_codes/main/data/uk_local_authorities.csv"
    df = pd.read_csv(url)
    
    # Keep only current authorities
    current = df[df["current-authority"] == True].copy()
    current = current.sort_values("official-name")
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Clear old data if re-running
    c.execute("DELETE FROM councils")
    
    for idx, row in current.iterrows():
        c.execute("""
            INSERT OR IGNORE INTO councils (id, name, nation, status)
            VALUES (?, ?, ?, 'pending')
        """, (idx + 1, row["official-name"], row["nation"]))
    
    conn.commit()
    count = c.execute("SELECT COUNT(*) FROM councils").fetchone()[0]
    conn.close()
    print(f"Loaded {count} current UK local authorities (numbered 1 to {count}).")

if __name__ == "__main__":
    load_councils()