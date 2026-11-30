import csv
from datetime import date, timedelta
from google.oauth2 import service_account
from googleapiclient.discovery import build

SITE_URL = "sc-domain:syedsblogs11.blogspot.com"

creds = service_account.Credentials.from_service_account_file(
    "key.json",
    scopes=["https://www.googleapis.com/auth/webmasters.readonly"],
)
service = build("searchconsole", "v1", credentials=creds)

end = date.today() - timedelta(days=3)   # GSC data lags 2-3 days
start = end - timedelta(days=27)

body = {
    "startDate": start.isoformat(),
    "endDate": end.isoformat(),
    "dimensions": ["page", "query"],
    "rowLimit": 1000,
}

result = service.searchanalytics().query(siteUrl=SITE_URL, body=body).execute()
rows = result.get("rows", [])
print(f"Rows returned: {len(rows)}")

filename = f"gsc_{start.isoformat()}_to_{end.isoformat()}.csv"

with open(filename, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["page", "query", "clicks", "impressions", "ctr", "position"])
    for r in rows:
        page, query = r["keys"]
        writer.writerow([
            page,
            query,
            r["clicks"],
            r["impressions"],
            round(r["ctr"], 4),
            round(r["position"], 1),
        ])

print(f"Saved to {filename}")