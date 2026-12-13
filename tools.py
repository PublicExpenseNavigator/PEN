import requests
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
import csv
from io import StringIO

load_dotenv()
CH_API_KEY = os.getenv("COMPANIES_HOUSE_API_KEY")

def search_contracts_finder(keyword: str, days_back: int = 30, limit: int = 15):
    since = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    url = "https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search"
    params = {"publishedFrom": since, "limit": limit, "keyword": keyword}
    try:
        r = requests.get(url, params=params, timeout=40)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}

def search_find_a_tender(keyword: str, days_back: int = 30, limit: int = 15):
    since = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%dT00:00:00")
    url = "https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages"
    params = {"updatedFrom": since, "limit": limit}
    try:
        r = requests.get(url, params=params, timeout=40)
        r.raise_for_status()
        data = r.json()
        releases = data.get("releases", [])
        filtered = [rel for rel in releases if keyword.lower() in str(rel).lower()]
        return {"releases": filtered[:limit]}
    except Exception as e:
        return {"error": str(e)}

def search_foreign_aid_grants(council_name: str, days_back: int = 90, limit: int = 20):
    since = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    keywords = [
        "foreign aid", "international development", "overseas", "humanitarian",
        "global", "developing countries", "aid", "FCDO", "DFID"
    ]
    results = []
    for keyword in keywords:
        url = "https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search"
        params = {
            "publishedFrom": since,
            "limit": 5,
            "keyword": f"{council_name} {keyword}"
        }
        try:
            r = requests.get(url, params=params, timeout=30)
            if r.status_code == 200:
                data = r.json()
                if data.get("releases"):
                    results.extend(data["releases"])
        except:
            pass
    seen = set()
    unique = []
    for item in results:
        oid = item.get("ocid") or str(item)[:100]
        if oid not in seen:
            seen.add(oid)
            unique.append(item)
    return {"releases": unique[:limit]}

def companies_house_search(company_name: str, items_per_page: int = 5):
    if not CH_API_KEY:
        return {"error": "No API key"}
    url = "https://api.company-information.service.gov.uk/search/companies"
    params = {"q": company_name, "items_per_page": items_per_page}
    try:
        r = requests.get(url, params=params, auth=(CH_API_KEY, ""), timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}

def get_company_officers(company_number: str):
    if not CH_API_KEY:
        return {"error": "No API key"}
    url = f"https://api.company-information.service.gov.uk/company/{company_number}/officers"
    try:
        r = requests.get(url, auth=(CH_API_KEY, ""), timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}

def get_company_psc(company_number: str):
    if not CH_API_KEY:
        return {"error": "No API key"}
    url = f"https://api.company-information.service.gov.uk/company/{company_number}/persons-with-significant-control"
    try:
        r = requests.get(url, auth=(CH_API_KEY, ""), timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}

def find_spending_csv_link(council_name: str):
    try:
        search_url = "https://www.data.gov.uk/api/3/action/package_search"
        query = f"{council_name} expenditure over 500 OR spending over 500"
        params = {"q": query, "rows": 5}
        r = requests.get(search_url, params=params, timeout=20)
        r.raise_for_status()
        results = r.json().get("result", {}).get("results", [])
        for package in results:
            for resource in package.get("resources", []):
                url = resource.get("url", "")
                fmt = resource.get("format", "").upper()
                if fmt in ("CSV", "CSV ") and url.lower().endswith(".csv"):
                    if any(word in url.lower() or word in package.get("title", "").lower()
                           for word in ["spend", "expenditure", "payment", "500"]):
                        return url
        return None
    except Exception:
        return None

def get_council_spending(council_name: str, max_rows: int = 30):
    csv_url = find_spending_csv_link(council_name)
    if not csv_url:
        return {
            "status": "no_source_found",
            "council": council_name,
            "payments": [],
            "note": "No direct CSV link found on data.gov.uk"
        }
    try:
        r = requests.get(csv_url, timeout=30)
        r.raise_for_status()
        content = r.content.decode("utf-8", errors="ignore")
        reader = csv.DictReader(StringIO(content))
        payments = []
        for i, row in enumerate(reader):
            if i >= max_rows:
                break
            payments.append(dict(row))
        return {
            "status": "success",
            "council": council_name,
            "source": csv_url,
            "payments": payments
        }
    except Exception as e:
        return {
            "status": "error",
            "council": council_name,
            "error": str(e),
            "payments": [],
            "attempted_url": csv_url
        }