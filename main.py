from database import init_db, get_next_councils, mark_council_processed
from agent import analyse_council, MONEY_AT_RISK
import sqlite3
from pathlib import Path
import time

DB_PATH = Path("data/councils.db")

def get_totals():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    total = c.execute("SELECT COUNT(*) FROM councils").fetchone()[0]
    pending = c.execute("SELECT COUNT(*) FROM councils WHERE status='pending'").fetchone()[0]
    conn.close()
    return total, pending

def process_one(council):
    cid, name, nation = council
    try:
        count = analyse_council(cid, name)
        mark_council_processed(cid)
        return name, count, None
    except Exception as e:
        return name, 0, str(e)

def main():
    init_db()
    total, pending = get_totals()
    done = total - pending

    print("PEN - Public Expenditure Navigator")
    print(f"Total: {total} | Done: {done} | Remaining: {pending}")
    print("-" * 50)

    if pending == 0:
        print("All councils already processed.")
        return

    processed = 0

    while True:
        batch = get_next_councils(limit=1)
        if not batch:
            break

        council = batch[0]
        name = council[1]

        print(f"\nProcessing: {name}")
        result_name, count, error = process_one(council)

        if error:
            print(f"  Error: {error}")
        else:
            print(f"  Done ({count} findings)")

        processed += 1
        current = done + processed
        percent = int((current / total) * 100)
        print(f"Progress: {percent}%  ({current}/{total})")

        time.sleep(1)

    print("\nFinished.")
    print(f"Total money at risk tracked this run: £{MONEY_AT_RISK:,.0f}")

if __name__ == "__main__":
    main()