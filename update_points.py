#!/usr/bin/env python3
"""
تحديث بيانات النقاط والترتيب في index.html
الاستخدام: python3 update_points.py <gb_token>
"""
import sys, json, re, urllib.request
from datetime import datetime, timedelta

TOKEN = sys.argv[1] if len(sys.argv) > 1 else input("الصق الـ gb_token: ").strip()

HEADERS_API = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/json",
    "Origin": "https://business.gathern.co",
    "Referer": "https://business.gathern.co/",
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
}

HEADERS_SEARCH = {
    "Accept": "application/json",
    "Origin": "https://gathern.co",
    "Referer": "https://gathern.co/search",
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
}

CITIES = {
    "kharj": {"city_id": "1061"},
    "majma": {"city_id": "24"},
}

def fetch_points():
    BASE = "https://msapi.gathern.co/search/api/v1/hosts/units/points?sort_by=total_points&sort_order=desc&per_page=20"
    all_units = []
    page = 1
    while True:
        req = urllib.request.Request(f"{BASE}&page={page}", headers=HEADERS_API)
        with urllib.request.urlopen(req) as r:
            d = json.loads(r.read())
        units = d["data"]["units"]
        all_units.extend(units)
        print(f"  نقاط - صفحة {page}: {len(units)} وحدة")
        if not d["data"]["pagination"]["hasNextPage"]:
            break
        page += 1
    return all_units


def classify_units(units_data):
    """تصنيف الوحدات حسب المدينة بناءً على اسمها"""
    kharj, majma = [], []
    for u in units_data:
        uid = str(u['unitId'])
        name = u.get('unitName', '')
        if 'مجمعة' in name or 'MJ' in name:
            majma.append(uid)
        else:
            kharj.append(uid)
    return kharj, majma


def fetch_rankings(units_data):
    today    = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")
    tomorrow = (datetime.now() + timedelta(days=6)).strftime("%Y-%m-%d")
    rankings = {}

    kharj_ids, majma_ids = classify_units(units_data)
    city_units = {"kharj": kharj_ids, "majma": majma_ids}

    for city_key, cfg in CITIES.items():
        target_units = city_units[city_key]
        cid = cfg["city_id"]
        print(f"  ترتيب - {city_key} (city_id={cid})...")

        base = (f"https://msapi.gathern.co/search/api/v1/search-units"
                f"?city_id[]={cid}&city={cid}&check_in={today}&check_out={tomorrow}"
                f"&orderby=points&lang=ar&per_page=24&page=")

        all_ids = []
        page = 1
        while True:
            try:
                req = urllib.request.Request(base + str(page), headers=HEADERS_SEARCH)
                with urllib.request.urlopen(req, timeout=15) as r:
                    d = json.loads(r.read())
                items = d.get('items', [])
                if not items: break
                all_ids.extend([str(i.get('unit_id','')) for i in items])
                total_pages = d.get('_meta',{}).get('pageCount',1)
                if page >= total_pages: break
                page += 1
            except Exception as e:
                print(f"    صفحة {page} خطأ: {e}")
                break

        city_rankings = {}
        for uid in target_units:
            if uid in all_ids:
                city_rankings[uid] = all_ids.index(uid) + 1

        print(f"    النتيجة: {len(city_rankings)}/{len(target_units)} وحدة ظهرت من {len(all_ids)}")
        rankings[city_key] = city_rankings

    return rankings


def update_html(units_data, rankings):
    with open("index.html") as f:
        html = f.read()

    new_units = json.dumps(units_data, ensure_ascii=False)
    html = re.sub(r'const EMBEDDED_DATA = \[.*?\];',
                  f'const EMBEDDED_DATA = {new_units};', html, flags=re.DOTALL)

    new_rank = json.dumps(rankings, ensure_ascii=False)
    if 'const EMBEDDED_RANK' in html:
        html = re.sub(r'const EMBEDDED_RANK = \{.*?\};',
                      f'const EMBEDDED_RANK = {new_rank};', html, flags=re.DOTALL)
    else:
        html = html.replace('const EMBEDDED_DATA',
                            f'const EMBEDDED_RANK = {new_rank};\nconst EMBEDDED_DATA')

    old_switch = """function switchCity(city, btn){
  document.querySelectorAll('.city-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  currentCity = city;
  renderUnits();
}"""
    new_switch = """function switchCity(city, btn){
  document.querySelectorAll('.city-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  currentCity = city;
  rankData = {};
  if(typeof EMBEDDED_RANK !== 'undefined') Object.assign(rankData, EMBEDDED_RANK[city]||{});
  renderUnits();
  const rr = document.getElementById('rank-results');
  if(rr && rr.innerHTML) rr.innerHTML = buildRankTable(city==='kharj'?UNITS_KHARJ:UNITS_MAJMA,'done');
}"""
    if old_switch in html:
        html = html.replace(old_switch, new_switch)

    old_init_end = "  loadAll();\n}"
    new_init_end = """  loadAll();
  rankData = {};
  if(typeof EMBEDDED_RANK !== 'undefined') Object.assign(rankData, EMBEDDED_RANK[currentCity]||{});
  const rr = document.getElementById('rank-results');
  if(rr) rr.innerHTML = buildRankTable(currentCity==='kharj'?UNITS_KHARJ:UNITS_MAJMA,'done');
}"""
    if old_init_end in html:
        html = html.replace(old_init_end, new_init_end, 1)

    with open("index.html", "w") as f:
        f.write(html)


if __name__ == "__main__":
    print("جاري جلب بيانات النقاط...")
    units = fetch_points()
    print(f"المجموع: {len(units)} وحدة\n")

    print("جاري جلب ترتيب البحث...")
    rankings = fetch_rankings(units)

    print("\nجاري تحديث index.html...")
    update_html(units, rankings)
    print(f"تم التحديث ✓ ({datetime.now().strftime('%Y-%m-%d %H:%M')})")
