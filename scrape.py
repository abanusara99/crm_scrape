import json
import re
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://analyst-assessment-production.up.railway.app"
LIST_URL = BASE + "/communities"
HEADERS = {"User-Agent": "Mozilla/5.0"}

LABELS = {"address", "care offerings", "administrator", "phone"}
# Labels whose value is a single line. Other fields can span several lines.
ONE_LINE = {"administrator", "phone"}

# "Maplewood, OH 44280" -> city, state, zip
CITY_STATE_ZIP = re.compile(r"^(.*),\s*([A-Z]{2})\s+(\d{5})(?:-\d{4})?$")


def get_html(url):
    resp = requests.get(url, timeout=15, headers=HEADERS)
    resp.raise_for_status()
    return resp.text


def get_detail_links():
    """Return the unique community detail URLs listed on /communities."""
    soup = BeautifulSoup(get_html(LIST_URL), "html.parser")
    links = []
    for a in soup.find_all("a", href=True):
        href = urljoin(BASE, a["href"])
        # Detail pages look like /communities/bellhaven-of-maplewood
        if "/communities/" in href and href.rstrip("/") != LIST_URL:
            if href not in links:
                links.append(href)
    return links


def parse_detail(url):
    soup = BeautifulSoup(get_html(url), "html.parser")

    h1 = soup.find("h1")
    name = h1.get_text(" ", strip=True) if h1 else ""

    lines = [t.strip() for t in soup.get_text("\n", strip=True).splitlines() if t.strip()]

    fields = {"address": [], "care_offerings": [], "administrator": [], "phone": []}
    key_map = {
        "address": "address",
        "care offerings": "care_offerings",
        "administrator": "administrator",
        "phone": "phone",
    }

    current = None
    for line in lines:
        label = line.lower()
        if label in LABELS:
            current = key_map[label]
            continue
        if current is None:
            continue  # text before the first label (menus, headings) is ignored
        if current in ONE_LINE and fields[current]:
            continue  # keep only the first line after administrator and phone
        fields[current].append(line)

    address_text = " ".join(fields["address"])
    city = state = zip_code = ""
    m = CITY_STATE_ZIP.match(fields["address"][-1]) if fields["address"] else None
    if m:
        street_parts = fields["address"][:-1]
        city, state, zip_code = m.group(1), m.group(2), m.group(3)
        street = " ".join(street_parts)
    else:
        street = address_text

    return {
        "name": name,
        "href": url,
        "street": street,
        "city": city,
        "state": state,
        "zip": zip_code,
        "care_offerings": fields["care_offerings"],
        "administrator": " ".join(fields["administrator"]),
        "phone": " ".join(fields["phone"]),
    }


def main():
    links = get_detail_links()
    print(f"Found {len(links)} community pages")

    communities = []
    for url in links:
        data = parse_detail(url)
        communities.append(data)
        print(data)
        time.sleep(0.5)  # be polite to the server

    with open("communities.json", "w", encoding="utf-8") as f:
        json.dump(communities, f, indent=2, ensure_ascii=False)
    print("Saved communities.json")


if __name__ == "__main__":
    main()