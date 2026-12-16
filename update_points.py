#!/usr/bin/env python3
"""
تحديث بيانات النقاط في points.html
الاستخدام: python3 update_points.py <gb_token>
"""
import sys, json, re, urllib.request
from datetime import datetime

TOKEN = sys.argv[1] if len(sys.argv) > 1 else input("الصق الـ gb_token: ").strip()
BASE = "https://msapi.gathern.co/search/api/v1/hosts/units/points?sort_by=total_points&sort_order=desc&per_page=20"
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/json",
    "Origin": "https://business.gathern.co",
    "Referer": "https://business.gathern.co/",
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
}

print("جاري جلب البيانات...")
all_units = []
page = 1
while True:
    req = urllib.request.Request(f"{BASE}&page={page}", headers=HEADERS)
    with urllib.request.urlopen(req) as r:
        d = json.loads(r.read())
    units = d["data"]["units"]
    all_units.extend(units)
    print(f"  صفحة {page}: {len(units)} وحدة")
    if not d["data"]["pagination"]["hasNextPage"]:
        break
    page += 1

print(f"المجموع: {len(all_units)} وحدة")

html_path = "index.html"
with open(html_path) as f:
    html = f.read()

new_data = json.dumps(all_units, ensure_ascii=False)
html = re.sub(r'const EMBEDDED_DATA = \[.*?\];', f'const EMBEDDED_DATA = {new_data};', html, flags=re.DOTALL)

with open(html_path, 'w') as f:
    f.write(html)

print(f"تم التحديث ✓ ({datetime.now().strftime('%Y-%m-%d %H:%M')})")
