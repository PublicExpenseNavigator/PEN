from database import get_recent_findings
from pathlib import Path
from datetime import datetime
import csv

def show():
    rows = get_recent_findings(80)
    if not rows:
        print("No findings yet.")
        return
    print(f"\n=== Latest {len(rows)} Findings ===\n")
    for i, (person, issue, amount, conf, expl, src, council) in enumerate(rows, 1):
        print(f"{i}. {person}")
        print(f"   Issue: {issue}")
        print(f"   Amount: {amount} | Confidence: {conf}")
        print(f"   Council: {council}")
        print(f"   {expl[:280]}...")
        print(f"   Source: {src}\n")

def export_csv():
    rows = get_recent_findings(500)
    Path("reports").mkdir(exist_ok=True)
    fn = Path("reports") / f"findings_{datetime.now():%Y-%m-%d}.csv"
    with open(fn, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Person", "Issue", "Amount", "Confidence", "Explanation", "Source", "Council"])
        w.writerows(rows)
    print(f"Exported to {fn}")

if __name__ == "__main__":
    show()
    export_csv()