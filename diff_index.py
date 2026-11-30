import csv
import glob
import json
import os
import urllib.request

def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {r["url"]: r for r in csv.DictReader(f)}

files = sorted(glob.glob("index_status_*.csv"))
if len(files) < 2:
    print("Need at least 2 snapshots. Run inspect_urls.py again on another day.")
    raise SystemExit

old_file, new_file = files[-2], files[-1]
old, new = load(old_file), load(new_file)

alerts = []

for url, row in new.items():
    if url not in old:
        alerts.append(f"NEW URL: {url} -> {row['coverage_state']}")
        continue
    before, after = old[url], row
    if before["verdict"] != after["verdict"] or before["coverage_state"] != after["coverage_state"]:
        alerts.append(
            f"CHANGED: {url}\n"
            f"   {before['verdict']} / {before['coverage_state']}  ->  "
            f"{after['verdict']} / {after['coverage_state']}"
        )
    if before["google_canonical"] and before["google_canonical"] != after["google_canonical"]:
        alerts.append(f"CANONICAL CHANGED: {url}\n   {before['google_canonical']} -> {after['google_canonical']}")

for url in old:
    if url not in new:
        alerts.append(f"URL MISSING FROM SITEMAP: {url}")

print(f"Compared {old_file} -> {new_file}")

if not alerts:
    print("No changes.")
    raise SystemExit

message = f"*Index status changes ({len(alerts)})*\n" + "\n".join(alerts)
print(message)

webhook = os.environ.get("SLACK_WEBHOOK_URL")
if webhook:
    req = urllib.request.Request(
        webhook,
        data=json.dumps({"text": message}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    urllib.request.urlopen(req)
    print("Sent to Slack.")