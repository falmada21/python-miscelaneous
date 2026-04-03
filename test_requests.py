import requests
from bs4 import BeautifulSoup

BASE_URL = "https://tramiteselectronicos02.cofepris.gob.mx/BuscadorPublicoRegistrosSanitarios/BusquedaRegistroSanitario.aspx"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Content-Type": "application/x-www-form-urlencoded",
    "Referer": BASE_URL,
    "Origin": "https://tramiteselectronicos02.cofepris.gob.mx",
}

def get_viewstate(session):
    """Step 1: GET the page to extract fresh ASP.NET tokens"""
    response = session.get(BASE_URL, headers=HEADERS)
    soup = BeautifulSoup(response.text, "html.parser")

    return {
        "__VIEWSTATE": soup.find("input", {"id": "__VIEWSTATE"})["value"],
        "__VIEWSTATEGENERATOR": soup.find("input", {"id": "__VIEWSTATEGENERATOR"})["value"],
        "__EVENTVALIDATION": soup.find("input", {"id": "__EVENTVALIDATION"})["value"],
    }

def search(keyword, argumento="1"):
    """Step 2: POST with tokens + keyword and parse results"""
    session = requests.Session()

    tokens = get_viewstate(session)
    print(f"✅ Tokens fetched. Searching for: {keyword}")

    payload = {
        "__EVENTTARGET": "ctl00$MainContent$ctl00",
        "__EVENTARGUMENT": "",
        "__LASTFOCUS": "",
        "__VIEWSTATE": tokens["__VIEWSTATE"],
        "__VIEWSTATEGENERATOR": tokens["__VIEWSTATEGENERATOR"],
        "__VIEWSTATEENCRYPTED": "",
        "__EVENTVALIDATION": tokens["__EVENTVALIDATION"],
        "ctl00$MainContent$DDL_Argumento": argumento,  # 1 = by name (adjust if needed)
        "ctl00$MainContent$txtSearchValue": keyword,
    }

    response = session.post(BASE_URL, data=payload, headers=HEADERS)
    print(f"Status: {response.status_code}")

    soup = BeautifulSoup(response.text, "html.parser")

    # Find results table — inspect the page to confirm the table ID/class
    table = soup.find("table")  # refine once we see the HTML
    if not table:
        print("⚠️ No table found in response. Check HTML below:")
        print(response.text[:2000])
        return []

    rows = table.find_all("tr")
    results = []
    for row in rows[1:]:  # skip header
        cols = [td.get_text(strip=True) for td in row.find_all("td")]
        if cols:
            results.append(cols)
            print(cols)

    print(f"\n✅ {len(results)} results found.")
    return results

# Run it
results = search("Glucosa")