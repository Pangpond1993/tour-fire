"""ตรวจจับอัตโนมัติว่าลิงก์ที่วางมาเป็นข้อมูลแบบไหน แล้วสร้างค่าตั้งค่าแหล่งข้อมูลให้ (ไม่ต้องเขียนโค้ด)
รองรับ: Google Sheet (แปลงเป็น CSV เอง) · ไฟล์/ลิงก์ CSV · JSON/API · หน้าเว็บ HTML ที่มีการ์ด "ช่วงวันเดินทาง + ราคาของรอบนั้น"
ผลลัพธ์ status:  active = ผ่านเกณฑ์ เปิดใช้เองได้ · needs_review = มีข้อมูลแต่ไม่ถึงเกณฑ์ ต้องให้คนตรวจและอนุมัติ · failed = ใช้ไม่ได้ (บอกสาเหตุ)"""
import csv, hashlib, io, json, pathlib, re, sys, urllib.parse
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from sources import common as C, validate, feed

SYN = {  # ชื่อคอลัมน์/คีย์ที่พบบ่อย (ไทย/อังกฤษ) → ฟิลด์มาตรฐาน — เทียบหลังตัดอักขระพิเศษและทำเป็นตัวพิมพ์เล็ก
 "id": ["programid", "tourid", "id", "code", "tourcode", "sku", "รหัส", "รหัสทัวร์", "รหัสโปรแกรม"],
 "title": ["title", "name", "tourname", "programname", "program", "ชื่อ", "ชื่อทัวร์", "ชื่อโปรแกรม", "โปรแกรม"],
 "url": ["url", "link", "href", "page", "ลิงก์", "ลิงค์", "เว็บ"],
 "country": ["country", "ประเทศ"], "destination": ["destination", "city", "จุดหมาย", "เมือง", "ปลายทาง"],
 "days": ["days", "day", "duration", "จำนวนวัน", "วัน"], "nights": ["nights", "night", "จำนวนคืน", "คืน"],
 "airline": ["airline", "carrier", "สายการบิน"], "direct": ["direct", "nonstop", "บินตรง"], "no_shop": ["noshop", "noshopping", "ไม่ลงร้าน"],
 "highlights": ["highlights", "highlight", "description", "ไฮไลท์", "รายละเอียด"],
 "start": ["depart", "departure", "departdate", "departuredate", "start", "startdate", "go", "from", "date", "วันเดินทาง", "วันที่เดินทาง", "ออกเดินทาง", "วันไป"],
 "end": ["return", "returndate", "end", "enddate", "back", "to", "วันกลับ", "กลับ"],
 "price": ["price", "adultprice", "adult", "saleprice", "thb", "amount", "ราคา", "ราคาขาย", "ราคาผู้ใหญ่"],
 "price_old": ["oldprice", "normalprice", "originalprice", "regularprice", "was", "listprice", "ราคาเดิม", "ราคาปกติ"],
 "seats": ["seats", "seatsleft", "left", "available", "remaining", "ที่นั่ง", "ที่นั่งเหลือ", "เหลือ"], "status": ["status", "availability", "สถานะ"],
 "child": ["child", "childprice", "ราคาเด็ก"], "fire": ["fire", "hot", "promo", "ไฟไหม้", "โปรไฟไหม้"]}
norm = lambda h: re.sub(r"[^0-9a-zก-๙]", "", str(h).lower())

def sheet_to_csv(url):
    m = re.match(r"https://docs\.google\.com/spreadsheets/d/([\w-]+)", url)
    if not m or "output=csv" in url or "format=csv" in url: return url
    gid = (re.search(r"[#&?]gid=(\d+)", url) or [None, "0"])[1]; return f"https://docs.google.com/spreadsheets/d/{m.group(1)}/export?format=csv&gid={gid}"
def slug(url, name=None):
    host = urllib.parse.urlparse(url).hostname or "src"; base = re.sub(r"[^a-z0-9]+", "_", (name or host.replace("www.", "")).lower()).strip("_")[:18] or "src"
    return f"{base}_{hashlib.md5(url.encode()).hexdigest()[:6]}"
def map_fields(keys):
    """จับคู่คีย์กับฟิลด์มาตรฐาน: เทียบตรงตัวก่อน แล้วค่อยเทียบแบบมีคำอยู่ในชื่อ; แต่ละคีย์ใช้ได้ครั้งเดียว"""
    nk = {k: norm(k) for k in keys}; used, out = set(), {}
    for fld, syns in SYN.items():
        hit = next((k for k, n in nk.items() if n in syns and k not in used), None) or next((k for k, n in nk.items() if k not in used and any(len(s) >= 4 and s in n for s in syns)), None)
        if hit: out[fld] = hit; used.add(hit)
    return out
def _flat_keys(rec, depth=0, pre=""):
    for k, v in rec.items():
        if isinstance(v, dict) and depth < 2: yield from _flat_keys(v, depth + 1, pre + k + ".")
        elif not isinstance(v, (dict, list)): yield pre + k
def _find_records(data, path="", depth=0):
    best = (0, None, "")
    if isinstance(data, list) and data and isinstance(data[0], dict): best = (len(data), data, path)
    if isinstance(data, dict) and depth < 3:
        for k, v in data.items():
            c = _find_records(v, (path + "." if path else "") + k, depth + 1)
            if c[0] > best[0]: best = c
    return best

def build_cfg(url, text, ctype, name):
    sid = slug(url, name); base = {"id": sid, "name": name or (urllib.parse.urlparse(url).hostname or sid).replace("www.", ""), "url": url, "site": f"{urllib.parse.urlparse(url).scheme}://{urllib.parse.urlparse(url).netloc}", "user_supplied": True}
    t = text.lstrip("﻿").lstrip()
    if t[:1] in "[{" or "json" in (ctype or ""):
        try: data = json.loads(t)
        except Exception: data = None
        if data is not None:
            n, recs, path = _find_records(data)
            if not n: return None, "พบ JSON แต่ไม่พบรายการข้อมูล (list ของออบเจ็กต์)"
            sample = recs[0]; fm = map_fields(list(_flat_keys(sample))); dep = None
            for k, v in sample.items():                                           # โปรแกรมที่มีรอบซ้อนข้างใน
                if isinstance(v, list) and v and isinstance(v[0], dict):
                    dm = map_fields(list(_flat_keys(v[0])))
                    if "start" in dm and "price" in dm: dep = (k, dm)
            cfg = {**base, "kind": "json", "records_path": path, "fields": {k: v for k, v in fm.items()}, "url_fallback": url}
            if dep: cfg["departures_path"], cfg["dep_fields"] = dep[0], dep[1]
            return cfg, None
    if "html" in (ctype or "") or re.search(r"<(html|body|div|a)\b", t[:3000], re.I):
        return {**base, "kind": "auto_html", "max_pages": 3}, None
    try:
        rows = list(csv.DictReader(io.StringIO(t)))
        if rows and len(rows[0]) >= 3: return {**base, "kind": "csv", "fields": map_fields(list(rows[0].keys())), "url_fallback": url}, None
    except Exception: pass
    return None, "ไม่รู้จักรูปแบบข้อมูล (ไม่ใช่ CSV / JSON / หน้า HTML)"

def coverage(progs):
    deps = [d for p in progs for d in p["departures"]]; pct = lambda f, xs: round(100 * sum(1 for x in xs if f(x)) / max(1, len(xs)))
    return {"สายการบิน": pct(lambda p: p.get("airline"), progs), "จำนวนวัน": pct(lambda p: p.get("days"), progs), "ประเทศ": pct(lambda p: p.get("country_th"), progs), "ราคาเดิม(รอบ)": pct(lambda d: d.get("adult_old"), deps), "จำนวนที่นั่ง(รอบ)": pct(lambda d: d.get("seats_left") is not None, deps)}

def detect(url, name=None, ttl=0):
    """ตรวจจับ + ทดลองดึง 1 รอบ + ตรวจ → dict ผลลัพธ์ (ไม่เขียนอะไรลงดิสก์/ฐานข้อมูล)"""
    res = {"url": url, "status": "failed", "reasons": [], "cfg": None, "report": {}, "samples": []}
    try: C.assert_public_url(url)
    except Exception as e: res["reasons"].append(str(e)); return res
    url = sheet_to_csv(url); res["fetch_url"] = url
    try:
        text = C.get(url, ttl=ttl, tag="detect", guard=True)
        if not text: raise RuntimeError("ดึงลิงก์ไม่ได้ (ว่าง/ถูกปฏิเสธ/หมดเวลา)")
    except Exception as e: res["reasons"].append(f"ดึงลิงก์ไม่ได้: {e}"); return res
    if len(text) < 200: res["reasons"].append("เนื้อหาสั้นเกินไป"); return res
    cfg, err = build_cfg(url, text, "", name)
    if err: res["reasons"].append(err); return res
    res["cfg"], res["kind"] = cfg, cfg["kind"]; need = {"id", "start", "price"}
    if cfg["kind"] in ("csv", "json"):
        f = cfg.get("dep_fields") if cfg.get("departures_path") else cfg["fields"]; fl = {**cfg["fields"], **(cfg.get("dep_fields") or {})}
        miss = [k for k in ("start", "price") if k not in fl] + ([] if ("end" in fl or "days" in fl) else ["end (วันกลับ) หรือ days"]) + ([] if ("id" in fl or "title" in fl) else ["id หรือ title"])
        if miss: res["reasons"].append("หาคอลัมน์ที่จำเป็นไม่พบ: " + ", ".join(miss) + " — แก้ชื่อคอลัมน์หรือกำหนด fields เองใน sources.json"); res["status"] = "failed"; return res
        if "end" not in fl and "days" in fl: cfg["derive_end_from_days"] = True; res["reasons"].append("ฟีดไม่มีวันกลับ: คำนวณจากจำนวนวัน (ตามที่ฟีดระบุ)")
    try:
        src = feed.make(cfg); raw = src.fetch()
    except Exception as e: res["reasons"].append(f"ทดลองดึงไม่สำเร็จ: {e}"); return res
    ok, rep = validate.clean(raw, cfg["id"]); st = getattr(src, "stats", None)
    pairing = None
    if st: pairing = round(st["departures"] / max(1, st["departures"] + st["skipped_dates"]), 2)
    res["report"] = {"programs_in": rep["programs_in"], "programs_ok": len(ok), "rejected": rep["rejected"], "departures": sum(len(p["departures"]) for p in ok), "reasons": rep["reasons"], "pairing_rate": pairing, "coverage": coverage(ok)}
    res["samples"] = [{"title": p["title"][:70], "url": p["url"], "country": p.get("country_th"), "first": p["departures"][0]} for p in ok[:3]]
    rej_rate = rep["rejected"] / max(1, rep["programs_in"])
    if not ok:
        res["reasons"].append("ไม่พบโปรแกรมที่มี ช่วงวันเดินทาง + ราคา ครบ" + (" — หน้านี้น่าจะโหลดข้อมูลด้วย JavaScript หรือแสดงแค่ราคาเริ่มต้น/เดือน (ตัวอ่านทั่วไปไม่เดาให้)" if cfg["kind"] == "auto_html" else "")); return res
    problems = []
    if len(ok) < 3: problems.append(f"พบโปรแกรมเพียง {len(ok)} รายการ (ต้องการ ≥3 จึงเปิดเองได้)")
    if rej_rate > 0.2: problems.append(f"ข้อมูลไม่ผ่านตรวจ {rep['rejected']}/{rep['programs_in']} โปรแกรม (>20%)")
    if pairing is not None and pairing < 0.9: problems.append(f"ช่วงวันที่ถูกจับคู่กับราคาได้ {int(pairing * 100)}% (<90%) — การ์ดอาจแสดงแค่ราคาเริ่มต้น")
    res["status"] = "active" if not problems else "needs_review"; res["reasons"] += problems; return res

def explain(r):
    print(f"ลิงก์: {r['url']}" + (f"\n  → {r['fetch_url']}" if r.get("fetch_url") and r["fetch_url"] != r["url"] else "")); print("ชนิดที่ตรวจพบ:", r.get("kind", "-"))
    rp = r.get("report") or {}
    if rp: print(f"อ่านได้ {rp['programs_in']} โปรแกรม · ผ่าน {rp['programs_ok']} · ถูกกัน {rp['rejected']} · รอบเดินทาง {rp['departures']}" + (f" · จับคู่วัน-ราคาได้ {int(rp['pairing_rate'] * 100)}%" if rp.get("pairing_rate") is not None else ""))
    for k, v in (rp.get("coverage") or {}).items(): print(f"   {k:<18}{v:>4}%")
    for s in r.get("samples", []): print("   ตัวอย่าง:", s["title"], "|", s.get("country") or "-", "|", s["first"]["start"], "฿" + str(s["first"]["adult"]))
    for x in r["reasons"]: print("  ·", x)
    print("ผล:", {"active": "ผ่าน — เปิดใช้เองได้", "needs_review": "รอตรวจ — ตรวจตัวอย่างแล้วอนุมัติเอง", "failed": "ใช้ไม่ได้"}[r["status"]])
