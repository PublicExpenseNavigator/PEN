from database import get_recent_findings
from datetime import datetime, timedelta
from pathlib import Path

def generate_priority_report():
    rows = get_recent_findings(200)
    if not rows:
        print("No findings yet.")
        return

    # Simple priority: High confidence first, then larger amounts
    def sort_key(row):
        conf = row[3] or "Low"
        conf_score = {"High": 3, "Medium": 2, "Low": 1}.get(conf, 1)
        return -conf_score

    priority = sorted(rows, key=sort_key)[:15]

    print("\n" + "="*60)
    print("PEN - DAILY PRIORITY REPORT")
    print(f"Generated: {datetime.now():%Y-%m-%d %H:%M}")
    print("="*60)

    for i, (person, issue, amount, conf, expl, src, council) in enumerate(priority, 1):
        print(f"\n{i}. {person}")
        print(f"   Council: {council}")
        print(f"   Issue: {issue}")
        print(f"   Amount: {amount} | Confidence: {conf}")
        print(f"   {expl[:300]}")
        print(f"   Source: {src}")

    print("\n" + "="*60)
    print("End of priority report (top findings only)")
    print("="*60)

if __name__ == "__main__":
    generate_priority_report()