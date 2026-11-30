import csv
import json
import sys
from datetime import date
from html.parser import HTMLParser
import requests

RULES = sys.argv[1] if len(sys.argv) > 1 else "schema_rules.json"

class JsonLdParser(HTMLParser):
    """Collects the contents of <script type="application/ld+json"> tags."""
    def __init__(self):
        super().__init__()
        self.in_ld = False
        self.buf = []
        self.blocks = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("type", "").lower() == "application/ld+json":
            self.in_ld, self.buf = True, []

    def handle_data(self, data):
        if self.in_ld:
            self.buf.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.in_ld:
            self.blocks.append("".join(self.buf))
            self.in_ld = False

def flatten(node, out):
    """Collect every typed object, including items inside @graph and nested lists."""
    if isinstance(node, list):
        for n in node:
            flatten(n, out)
    elif isinstance(node, dict):
        if "@type" in node:
            out.append(node)
        for v in node.values():
            if isinstance(v, (dict, list)):
                flatten(v, out)

def extract(html):
    parser = JsonLdParser()
    parser.feed(html)
    items, errors = [], []
    for i, block in enumerate(parser.blocks, 1):
        try:
            flatten(json.loads(block), items)
        except json.JSONDecodeError as e:
            errors.append(f"block {i}: invalid JSON ({e.msg})")
    return items, errors

def has_value(v):
    return v not in (None, "", [], {})

with open(RULES, encoding="utf-8") as f:
    templates = json.load(f)["templates"]

rows = []
for t in templates:
    problems = []
    try:
        r = requests.get(t["url"], timeout=20, headers={"User-Agent": "schema-validator/1.0"})
        if r.status_code != 200:
            problems.append(f"page returned {r.status_code}")
            items = []
        else:
            items, errors = extract(r.text)
            problems += errors
    except Exception as e:
        problems.append(f"request error: {e}")
        items = []

    found = {}
    for it in items:
        types = it["@type"] if isinstance(it["@type"], list) else [it["@type"]]
        for ty in types:
            found.setdefault(ty, []).append(it)

    for ty, fields in t["expect"].items():
        if ty not in found:
            problems.append(f"missing type {ty}")
            continue
        # pass if at least one object of that type has all required fields
        best_missing = None
        for obj in found[ty]:
            missing = [fld for fld in fields if not has_value(obj.get(fld))]
            if not missing:
                best_missing = []
                break
            if best_missing is None or len(missing) < len(best_missing):
                best_missing = missing
        if best_missing:
            problems.append(f"{ty} missing fields: {', '.join(best_missing)}")

    status = "FAIL" if problems else "PASS"
    rows.append([t["name"], t["url"], ", ".join(sorted(found)) or "none", status, "; ".join(problems)])
    print(status, t["name"], f"[found: {', '.join(sorted(found)) or 'none'}]",
          "-", "; ".join(problems) if problems else "")

filename = f"schema_check_{date.today().isoformat()}.csv"
with open(filename, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["template", "url", "types_found", "result", "problems"])
    w.writerows(rows)

failed = sum(1 for r in rows if r[3] == "FAIL")
print(f"\n{len(rows)} templates checked, {failed} failed. Saved to {filename}")
sys.exit(1 if failed else 0)