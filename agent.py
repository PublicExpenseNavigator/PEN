from langchain_ollama import ChatOllama
from tools import (
    search_contracts_finder, search_find_a_tender,
    companies_house_search, get_company_officers, get_company_psc,
    get_council_spending, search_foreign_aid_grants
)
from database import add_finding, record_supplier
import json
import re
from datetime import datetime

MONEY_AT_RISK = 0
CURRENT_REASON = "None yet"
DIRECTOR_MAP = {}
SUPPLIER_COUNTS = {}

llm = ChatOllama(model="qwen2.5:14b", temperature=0.1)

SYSTEM_PROMPT = """You are PEN – Public Expenditure Navigator (Detective Mode).

Rules:
- Only use the data provided. Never invent.
- Prioritise these red flags:
  1. Shared directors or related parties across suppliers
  2. Very new companies winning large contracts
  3. High-value single-source / direct awards
  4. Repeated awards to the same supplier
  5. Foreign aid or international development grants
  6. Prices significantly above typical rates
  7. Opaque ownership or overseas PSCs

Output only in this exact format:

- Person/Entity: [name]
- Potential issue: [short label]
- Estimated public-money amount at risk: [£ or unknown]
- Confidence: [High/Medium/Low]
- Short explanation: [2-4 sentences + source]

If nothing clear: No significant red flags found.
"""

def status(msg: str, percent: int):
    print(f"  {msg}  [{percent}%]  |  Money at risk: £{MONEY_AT_RISK:,.0f}  |  Reason: {CURRENT_REASON}")

def add_to_money_at_risk(amount_text: str):
    global MONEY_AT_RISK
    if not amount_text or "unknown" in amount_text.lower():
        return 0
    numbers = re.findall(r'([0-9,]+)', amount_text)
    for n in numbers:
        try:
            amount = int(n.replace(",", ""))
            MONEY_AT_RISK += amount
            return amount
        except:
            pass
    return 0

def set_reason(new_reason: str):
    global CURRENT_REASON
    if new_reason and new_reason != "None":
        CURRENT_REASON = new_reason[:80]

def track_directors(company_name, officers_data, psc_data):
    names = []
    if isinstance(officers_data, dict):
        for item in officers_data.get("items", []):
            name = item.get("name")
            if name:
                names.append(name.upper())
    if isinstance(psc_data, dict):
        for item in psc_data.get("items", []):
            name = item.get("name")
            if name:
                names.append(name.upper())
    for name in names:
        DIRECTOR_MAP.setdefault(name, []).append(company_name)

def detect_shared_directors():
    for director, companies in DIRECTOR_MAP.items():
        unique = list(set(companies))
        if len(unique) >= 2:
            return f"Shared director: {director}"
    return None

def detect_new_companies(ch_info):
    current_year = datetime.now().year
    for entry in ch_info:
        search = entry.get("search", {})
        if isinstance(search, dict) and search.get("items"):
            item = search["items"][0]
            date_str = item.get("date_of_creation", "")
            if date_str:
                try:
                    year = int(date_str[:4])
                    if current_year - year <= 2:
                        return f"New company: {entry['name'][:40]}"
                except:
                    pass
    return None

def detect_repeated_suppliers():
    for company, count in SUPPLIER_COUNTS.items():
        if count >= 3:
            return f"Repeated supplier: {company[:40]}"
    return None

def analyse_council(council_id: int, council_name: str):
    global CURRENT_REASON
    CURRENT_REASON = "Reviewing data"
    print(f"\nProcessing: {council_name}")

    status("Fetching Contracts Finder", 10)
    cf_data = search_contracts_finder(council_name, days_back=60, limit=15)

    status("Fetching Find a Tender", 18)
    ft_data = search_find_a_tender(council_name, days_back=60, limit=15)

    status("Searching foreign aid grants", 26)
    aid_data = search_foreign_aid_grants(council_name, days_back=120)

    status("Checking spending data", 34)
    spending_data = get_council_spending(council_name)

    status("Extracting suppliers", 42)
    combined = json.dumps(cf_data) + json.dumps(ft_data) + json.dumps(aid_data)
    companies = re.findall(
        r'(?:supplier|awarded|contractor|company)[\s:]*["\']?([A-Z][A-Za-z0-9\s&\.\-]{4,60}(?:Ltd|Limited|LLP|plc)?)',
        combined, re.IGNORECASE
    )
    companies = list(dict.fromkeys([c.strip() for c in companies if len(c.strip()) > 5]))[:5]

    for c in companies:
        SUPPLIER_COUNTS[c] = SUPPLIER_COUNTS.get(c, 0) + 1

    ch_info = []
    if companies:
        for i, company in enumerate(companies):
            pct = 42 + int(((i + 1) / len(companies)) * 18)
            status(f"Companies House: {company[:32]}", pct)
            search = companies_house_search(company)
            officers, psc = {}, {}
            if isinstance(search, dict) and search.get("items"):
                num = search["items"][0].get("company_number")
                if num:
                    officers = get_company_officers(num)
                    psc = get_company_psc(num)
                    track_directors(company, officers, psc)
                    record_supplier(company, council_name)
            ch_info.append({"name": company, "search": search, "officers": officers, "psc": psc})
    else:
        status("Companies House: none found", 60)

    reason = (detect_shared_directors() or
              detect_new_companies(ch_info) or
              detect_repeated_suppliers() or
              "High-value or pattern review")
    set_reason(reason)

    status("Analysing with detective rules", 70)

    summary = f"""
Council: {council_name}
Contracts Finder: {json.dumps(cf_data)[:3000]}
Find a Tender: {json.dumps(ft_data)[:3000]}
Foreign aid grants: {json.dumps(aid_data)[:2000]}
Spending: {json.dumps(spending_data)[:1500]}
Companies House: {json.dumps(ch_info)[:2500]}
Detective flags: {reason}
"""

    response = llm.invoke([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Apply detective mode. Flag clear risks only.\n{summary}"}
    ])

    status("Extracting and saving findings", 92)
    text = response.content

    saved = 0
    for block in re.split(r'(?=- Person/Entity:)', text):
        if "- Person/Entity:" not in block:
            continue
        try:
            person = re.search(r'- Person/Entity:\s*(.+?)(?:\n|$)', block).group(1).strip()
            issue = re.search(r'- Potential issue:\s*(.+?)(?:\n|$)', block).group(1).strip()
            amount = re.search(r'- Estimated public-money amount at risk:\s*(.+?)(?:\n|$)', block).group(1).strip()
            conf = re.search(r'- Confidence:\s*(.+?)(?:\n|$)', block)
            confidence = conf.group(1).strip() if conf else "Medium"
            explanation = re.search(r'- Short explanation:\s*(.+)', block, re.DOTALL).group(1).strip()
            explanation = re.sub(r'\n+', ' ', explanation)[:500]

            source = re.search(r'(https?://[^\s\)]+)', explanation)
            source = source.group(1) if source else "Public data"

            if len(person) < 3 or "no significant" in person.lower():
                continue

            added = add_to_money_at_risk(amount)
            set_reason(issue[:70])

            # Save immediately so the report updates straight away
            add_finding(council_id, person, issue, amount, confidence, explanation, source)
            saved += 1

            print(f"    → Flag saved: {person[:40]} | £{added:,} | {issue[:50]}")

        except Exception:
            continue

    status(f"Finished ({saved} findings)", 100)
    return saved