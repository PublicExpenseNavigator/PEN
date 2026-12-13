from langchain_ollama import ChatOllama
from tools import (
    search_contracts_finder, search_find_a_tender,
    companies_house_search, get_company_officers, get_company_psc,
    get_council_spending
)
from database import add_finding, record_supplier
import json
import re
import sys
import time
import threading

llm = ChatOllama(model="qwen2.5:14b", temperature=0.1)

SYSTEM_PROMPT = """You are PEN – Public Expenditure Navigator.

Rules:
- Only use the data provided. Never invent.
- Prioritise:
  1. Related parties (shared directors, family, recent employment)
  2. High-value single-source / direct awards
  3. Prices significantly above typical rates
  4. Very new companies or opaque ownership
  5. Repeated awards to the same supplier
  6. Large payments with little detail

Output only in this exact format:

- Person/Entity: [name]
- Potential issue: [short label]
- Estimated public-money amount at risk: [£ or unknown]
- Confidence: [High/Medium/Low]
- Short explanation: [2-4 sentences + source]

If nothing clear: No significant red flags found.
"""

def status(msg: str, percent: int):
    line = f"  {msg}  [{percent}%]"
    sys.stdout.write("\r" + " " * 110 + "\r")
    sys.stdout.write(line)
    sys.stdout.flush()

def pulsing_status(base_msg: str, start_percent: int, end_percent: int, stop_event: threading.Event):
    dots = ["", ".", "..", "..."]
    i = 0
    while not stop_event.is_set():
        # Slowly creep the percentage while waiting
        progress = min(i * 0.4, end_percent - start_percent - 1)
        current = int(start_percent + progress)
        line = f"  {base_msg}{dots[i % 4]}  [{current}%]"
        sys.stdout.write("\r" + " " * 110 + "\r")
        sys.stdout.write(line)
        sys.stdout.flush()
        time.sleep(0.7)
        i += 1

def apply_simple_rules(cf_data, ft_data, spending_data):
    flags = []
    combined = json.dumps(cf_data) + json.dumps(ft_data) + json.dumps(spending_data)
    if any(x in combined.lower() for x in ["direct award", "single source", "negotiated"]):
        flags.append("Possible single-source or direct award")
    values = re.findall(r'£\s*([0-9,]+)', combined)
    for v in values:
        try:
            amount = int(v.replace(",", ""))
            if amount > 250000:
                flags.append(f"High-value item (£{amount:,})")
        except:
            pass
    return flags

def analyse_council(council_id: int, council_name: str):
    print(f"\nProcessing: {council_name}")

    status("Fetching Contracts Finder", 8)
    cf_data = search_contracts_finder(council_name, days_back=45, limit=12)

    status("Fetching Find a Tender", 18)
    ft_data = search_find_a_tender(council_name, days_back=45, limit=12)

    status("Checking expenditure over £500", 28)
    spending_data = get_council_spending(council_name)

    status("Extracting possible suppliers", 38)
    combined = json.dumps(cf_data) + json.dumps(ft_data)
    companies = re.findall(
        r'(?:supplier|awarded|contractor|company)[\s:]*["\']?([A-Z][A-Za-z0-9\s&\.\-]{4,55}(?:Ltd|Limited|LLP|plc|PLC)?)',
        combined, re.IGNORECASE
    )
    companies = list(dict.fromkeys([c.strip() for c in companies if len(c.strip()) > 5]))[:4]

    ch_info = []
    if companies:
        for i, company in enumerate(companies):
            pct = 38 + int(((i + 1) / len(companies)) * 22)
            status(f"Companies House: {company[:36]}", pct)
            search = companies_house_search(company)
            officers, psc = {}, {}
            if isinstance(search, dict) and search.get("items"):
                num = search["items"][0].get("company_number")
                if num:
                    officers = get_company_officers(num)
                    psc = get_company_psc(num)
                    record_supplier(company, council_name)
            ch_info.append({"name": company, "search": search, "officers": officers, "psc": psc})
    else:
        status("Companies House: none found", 60)

    rule_flags = apply_simple_rules(cf_data, ft_data, spending_data)

    # Model step with slowly rising percentage
    stop_event = threading.Event()
    pulse = threading.Thread(
        target=pulsing_status,
        args=("Checking dealings, expenditure and grants", 62, 88, stop_event),
        daemon=True
    )
    pulse.start()

    summary = f"""
Council: {council_name}
Contracts Finder: {json.dumps(cf_data)[:4000]}
Find a Tender: {json.dumps(ft_data)[:4000]}
Spending over £500: {json.dumps(spending_data)[:2000]}
Companies House (officers + PSC): {json.dumps(ch_info)[:3500]}
Rule flags: {'; '.join(rule_flags) if rule_flags else 'None'}
"""

    response = llm.invoke([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Flag only clear red flags.\n{summary}"}
    ])

    stop_event.set()
    pulse.join(timeout=1)

    status("Extracting findings", 92)
    text = response.content

    saved = 0
    for block in re.split(r'(?=- Person/Entity:)', text):
        if "- Person/Entity:" not in block:
            continue
        try:
            person = re.search(r'- Person/Entity:\s*(.+?)(?:\n|$)', block).group(1).strip()
            issue = re.search(r'- Potential issue:\s*(.+?)(?:\n|$)', block).group(1).strip()
            amount = re.search(r'- Estimated public-money amount at risk:\s*(.+?)(?:\n|$)', block).group(1).strip()
            conf_match = re.search(r'- Confidence:\s*(.+?)(?:\n|$)', block)
            confidence = conf_match.group(1).strip() if conf_match else "Medium"
            explanation = re.search(r'- Short explanation:\s*(.+)', block, re.DOTALL).group(1).strip()
            explanation = re.sub(r'\n+', ' ', explanation)[:500]

            source = re.search(r'(https?://[^\s\)]+)', explanation)
            source = source.group(1) if source else "Public data"

            if len(person) < 3 or "no significant" in person.lower():
                continue

            add_finding(council_id, person, issue, amount, confidence, explanation, source)
            saved += 1
        except:
            continue

    status(f"Finished ({saved} findings)", 100)
    print()
    return saved