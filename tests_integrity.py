"""ทดสอบความถูกต้องของข้อมูล: (1) ทุกชั้นข้อมูลตรงกัน (2) สุ่มตรวจราคา/รหัสเทียบหน้าเว็บต้นทางที่แคชไว้ (3) ตรวจลิงก์ต้นทาง (4) ตรวจ invariants — เขียนผลเป็น JSON"""
import json, random, subprocess, sys, urllib.request, collections, hashlib, pathlib, re
sys.path.insert(0, "."); import store
R = {}; random.seed(7)
snap = store.load_latest(); api = json.load(urllib.request.urlopen("http://localhost:8000/api/deals"))
art = json.load(open("dist/artifact/deals.json", encoding="utf-8")); html = open("dist/tour-fire.html", encoding="utf-8").read()
emb = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1).replace("<\\/", "</"))
h = lambda d: hashlib.md5(json.dumps(d["programs"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
R["layers_identical"] = {"db_snapshot": h(snap), "api": h(api), "artifact_json": h(art), "standalone_html": h(emb), "all_equal": len({h(snap), h(api), h(art), h(emb)}) == 1}
ps = api["programs"]; deps = [(p, d) for p in ps for d in p["departures"]]
c = store.connect(); R["db_rows"] = {"programs_db": c.execute("select count(*) from programs where active=1").fetchone()[0], "programs_api": len(ps),
    "departures_distinct_db": c.execute("select count(*) from departures where active=1").fetchone()[0], "departure_rows_api": len(deps),
    "exact_duplicate_rows_collapsed_in_db": len(deps) - c.execute("select count(*) from departures where active=1").fetchone()[0]}
# invariants
bad = collections.Counter()
for p, d in deps:
    if not p.get("url", "").startswith("http"): bad["url_missing"] += 1
    if not p.get("id"): bad["source_id_missing"] += 1
    if d["price"] <= 0: bad["price<=0"] += 1
    if d["price_old"] and d["price_old"] <= d["price"]: bad["old<=price_still_shown_as_discount"] += 1
    if d["discount"] and d["price_old"] and abs(round((1 - d["price"] / d["price_old"]) * 100) - d["discount"]) > 0: bad["discount_miscalc"] += 1
    if d["seat"] == "full" and d.get("seats_left") not in (None, 0): bad["seat_conflict"] += 1
    if d["days_left"] < 0: bad["past_departure_present"] += 1
R["invariants_violations"] = dict(bad)
R["keys_unique"] = len({p["key"] for p in ps}) == len(ps)
# (2) source cross-check
ok = collections.Counter(); tot = collections.Counter(); miss = []
bysrc = collections.defaultdict(list)
for p, d in deps:
    if not d.get("dup") and d["seat"] != "full": bysrc[p["source"]].append((p, d))
for src, L in bysrc.items():
    for p, d in random.sample(L, min(25, len(L))):
        tot[src] += 1; token = p["id"] if src != "Mushroom Travel" else p["id"]; price = f'{d["price"]:,}'
        files = subprocess.run(["grep", "-rlF", "--", token, "cache"], capture_output=True, text=True).stdout.split()
        found = False
        for f in files:
            t = open(f, encoding="utf-8", errors="ignore").read()
            if price in t or str(d["price"]) in t: found = True; break
        ok[src] += found
        if not found: miss.append([src, p["id"], d["start"], d["price"]])
R["source_crosscheck"] = {s: f"{ok[s]}/{tot[s]}" for s in tot}; R["source_crosscheck_misses"] = miss[:10]
# (3) link check
L = {}; res = collections.Counter(); badl = []
for p in ps: L.setdefault(p["source"], []).append(p["url"])
for src, urls in L.items():
    for u in random.sample(urls, min(8, len(urls))):
        try:
            rq = urllib.request.Request(u, headers={"User-Agent": "FireTourAggregator/0.1 (link check)"}); code = urllib.request.urlopen(rq, timeout=25).status
        except urllib.error.HTTPError as e: code = e.code
        except Exception as e: code = str(e)[:40]
        res[(src, "ok" if code == 200 else "bad")] += 1
        if code != 200: badl.append([src, u, code])
R["links_checked"] = {f"{k[0]}:{k[1]}": v for k, v in res.items()}; R["links_bad"] = badl
json.dump(R, open("/tmp/integrity.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(R, ensure_ascii=False, indent=1))
