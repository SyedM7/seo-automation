import csv
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from google.oauth2 import service_account
from googleapiclient.discovery import build

SITE_URL = "sc-domain:syedsblogs11.blogspot.com"
SITEMAP = "https://syedsblogs11.blogspot.com/sitemap.xml"
MAX_URLS = 50  # API quota is about 2,000 inspections per day per property

creds = service_account.Credentials.from_service_account_file(
    "key.json",
    scopes=["https://www.googleapis.com/auth/webmasters.readonly"],
)
service = build("searchconsole", "v1", credentials=creds)

# 1. Get URLs from the sitemap
with urllib.request.urlopen(SITEMAP) as resp:
    tree = ET.parse(resp)
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
urls = [loc.text for loc in tree.findall(".//s:url/s:loc", ns)][:MAX_URLS]
print(f"Found {len(urls)} URLs in sitemap")

# 2. Inspect each URL
rows = []
for url in urls:
    try:
        res = service.urlInspection().index().inspect(
            body={"inspectionUrl": url, "siteUrl": SITE_URL}
        ).execute()
        idx = res["inspectionResult"]["indexStatusResult"]
        rows.append([
            url,
            idx.get("verdict", ""),
            idx.get("coverageState", ""),
            idx.get("lastCrawlTime", ""),
            idx.get("googleCanonical", ""),
            idx.get("robotsTxtState", ""),
            idx.get("indexingState", ""),
        ])
        print(url, "->", idx.get("coverageState", ""))
    except Exception as e:
        rows.append([url, "ERROR", str(e)[:100], "", "", "", ""])
        print(url, "-> ERROR", e)

# 3. Save to CSV
filename = f"index_status_{date.today().isoformat()}.csv"
with open(filename, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["url", "verdict", "coverage_state", "last_crawl",
                "google_canonical", "robots_txt", "indexing_state"])
    w.writerows(rows)

print(f"Saved to {filename}")
