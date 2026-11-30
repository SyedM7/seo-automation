import csv
import sys
from datetime import date
from urllib.parse import urljoin
import requests

INPUT = sys.argv[1] if len(sys.argv) > 1 else "redirect_map.csv"
MAX_HOPS = 10
session = requests.Session()
session.headers["User-Agent"] = "redirect-checker/1.0"

def trace(url):
    """Follow redirects manually and return the chain of (status, url)."""
    chain, seen = [], set()
    while len(chain) <= MAX_HOPS:
        if url in seen:
            return chain, "LOOP"
        seen.add(url)
        r = session.get(url, allow_redirects=False, timeout=15)
        chain.append((r.status_code, url))
        if r.status_code in (301, 302, 303, 307, 308):
            url = urljoin(url, r.headers.get("Location", ""))
        else:
            return chain, "OK"
    return chain, "TOO_MANY_HOPS"

def norm(u):
    return u.rstrip("/").lower()

results = []
with open(INPUT, newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        old, expected = row["old_url"].strip(), row["expected_url"].strip()
        try:
            chain, state = trace(old)
        except Exception as e:
            results.append([old, expected, "", "", "", "FAIL", f"Request error: {e}"])
            continue

        hops = len(chain) - 1
        first_status = chain[0][0]
        final_status, final_url = chain[-1]
        problems = []

        if state == "LOOP":
            problems.append("redirect loop")
        elif state == "TOO_MANY_HOPS":
            problems.append(f"more than {MAX_HOPS} hops")
        else:
            if hops == 0:
                problems.append("no redirect")
            elif first_status != 301:
                problems.append(f"first hop is {first_status}, expected 301")
            if hops > 1:
                problems.append(f"redirect chain ({hops} hops)")
            if final_status != 200:
                problems.append(f"final status {final_status}")
            if norm(final_url) != norm(expected):
                problems.append("wrong destination")

        status = "FAIL" if problems else "PASS"
        results.append([old, expected, hops, final_status, final_url, status, "; ".join(problems)])
        print(status, old, "->", final_url, f"({'; '.join(problems)})" if problems else "")

filename = f"redirect_check_{date.today().isoformat()}.csv"
with open(filename, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["old_url", "expected_url", "hops", "final_status", "final_url", "result", "problems"])
    w.writerows(results)

failed = sum(1 for r in results if r[5] == "FAIL")
print(f"\n{len(results)} checked, {failed} failed. Saved to {filename}")