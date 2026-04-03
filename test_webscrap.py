
import requests
from bs4 import BeautifulSoup
import time

BASE_URL = "https://tramiteselectronicos02.cofepris.gob.mx/BuscadorPublicoRegistrosSanitarios/BusquedaRegistroSanitario.aspx"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Content-Type": "application/x-www-form-urlencoded",
    "Referer": BASE_URL,
    "Origin": "https://tramiteselectronicos02.cofepris.gob.mx",
}

SEARCH_FILTERS = {
    "1": "Número Registro",
    "2": "Denominación Genérica",
    "3": "Denominación Distintiva",
    "4": "Tipo de Medicamento",
    "5": "Indicación Terapéutica",
    "6": "Titular del Registro Sanitario",
    "7": "Fabricante del Medicamento",
    "8": "Principio Activo",
}

def extract_tokens(html):
    """Extract ASP.NET hidden tokens from any HTML response"""
    soup = BeautifulSoup(html, "html.parser")
    def val(id):
        tag = soup.find("input", {"id": id})
        return tag["value"] if tag else ""
    return {
        "__VIEWSTATE":          val("__VIEWSTATE"),
        "__VIEWSTATEGENERATOR": val("__VIEWSTATEGENERATOR"),
        "__EVENTVALIDATION":    val("__EVENTVALIDATION"),
    }

def search_by_filter(session, keyword, argumento):
    """3-step ASP.NET flow: GET → dropdown postback → search postback"""

    # ── Step 1: GET fresh page and tokens ────────────────────────────────────
    r1 = session.get(BASE_URL, headers=HEADERS)
    tokens = extract_tokens(r1.text)

    # ── Step 2: POST dropdown change to get updated EVENTVALIDATION ──────────
    payload_ddl = {
        "__EVENTTARGET":        "ctl00$MainContent$DDL_Argumento",  # dropdown change
        "__EVENTARGUMENT":      "",
        "__LASTFOCUS":          "",
        "__VIEWSTATE":          tokens["__VIEWSTATE"],
        "__VIEWSTATEGENERATOR": tokens["__VIEWSTATEGENERATOR"],
        "__VIEWSTATEENCRYPTED": "",
        "__EVENTVALIDATION":    tokens["__EVENTVALIDATION"],
        "ctl00$MainContent$DDL_Argumento":  argumento,
        "ctl00$MainContent$txtSearchValue": "",
    }
    r2 = session.post(BASE_URL, data=payload_ddl, headers=HEADERS)
    tokens = extract_tokens(r2.text)  # fresh tokens after dropdown change

    # ── Step 3: POST the actual search ───────────────────────────────────────
    payload_search = {
        "__EVENTTARGET":        "ctl00$MainContent$ctl00",  # search button
        "__EVENTARGUMENT":      "",
        "__LASTFOCUS":          "",
        "__VIEWSTATE":          tokens["__VIEWSTATE"],
        "__VIEWSTATEGENERATOR": tokens["__VIEWSTATEGENERATOR"],
        "__VIEWSTATEENCRYPTED": "",
        "__EVENTVALIDATION":    tokens["__EVENTVALIDATION"],
        "ctl00$MainContent$DDL_Argumento":  argumento,
        "ctl00$MainContent$txtSearchValue": keyword,
    }
    r3 = session.post(BASE_URL, data=payload_search, headers=HEADERS)

    if r3.status_code != 200:
        print(f"  ⚠️  HTTP {r3.status_code}")
        return []

    # ── Debug: save HTML for filter 2 on first run ───────────────────────────
    if argumento == "2":
        with open("debug_response.html", "w", encoding="utf-8") as f:
            f.write(r3.text)

    # ── Parse results table ───────────────────────────────────────────────────
    soup = BeautifulSoup(r3.text, "html.parser")
    table = soup.find("table")
    if not table:
        return []

    results = []
    for row in table.find_all("tr")[1:]:
        cols = [td.get_text(strip=True) for td in row.find_all("td")]
        if cols:
            results.append({"filter": SEARCH_FILTERS[argumento], "data": cols})
    return results

def search_all_filters(keyword):
    all_results = []
    seen = set()

    for arg, label in SEARCH_FILTERS.items():
        print(f"🔍 Searching by [{label}]...", end=" ", flush=True)
        session = requests.Session()
        try:
            results = search_by_filter(session, keyword, arg)
            new_count = 0
            for r in results:
                key = tuple(r["data"])
                if key not in seen:
                    seen.add(key)
                    all_results.append(r)
                    new_count += 1
            print(f"{new_count} new results")
        except Exception as e:
            print(f"ERROR: {e}")
        time.sleep(1)

    print(f"\n✅ Total unique results for '{keyword}': {len(all_results)}")
    return all_results

def print_results(results):
    for i, r in enumerate(results, 1):
        print(f"\n[{i}] Via [{r['filter']}]: {' | '.join(r['data'])}")

# ── Run ───────────────────────────────────────────────────────────────────────
keyword = "paracetamol"
results = search_all_filters(keyword)
print_results(results)
