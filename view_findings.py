from database import get_recent_findings, init_db

def show():
    init_db()
    rows = get_recent_findings(80)
    if not rows:
        print("No findings yet. Run PEN first.")
        return

    print(f"\n{'='*80}")
    print(f"PEN FINDINGS ({len(rows)} most recent)")
    print(f"{'='*80}\n")

    for row in rows:
        person, issue, amount, confidence, explanation, source, council, created = row
        print(f"Council:     {council or 'Unknown'}")
        print(f"Entity:      {person}")
        print(f"Issue:       {issue}")
        print(f"Amount:      {amount}")
        print(f"Confidence:  {confidence}")
        print(f"Source:      {source}")
        print(f"Explanation: {(explanation or '')[:300]}")
        print("-" * 80)

if __name__ == "__main__":
    show()