"""รวมข้อมูลทุกแหล่ง -> ปรับรูปแบบ -> จัดหมวด/ให้คะแนน -> ตรวจการเปลี่ยนแปลง"""
import importlib, json, os, re, sqlite3, threading, time, hashlib, pathlib, sys
from datetime import date, datetime

ROOT = pathlib.Path(__file__).parent
CONFIG_PATH = pathlib.Path(os.environ.get("TF_SOURCES_CONFIG", ROOT / "sources.json"))
def load_config():
    try: return json.loads(CONFIG_PATH.read_text("utf-8"))
    except Exception: return {"enabled": ["tourkrub", "tourwow", "etravelway", "travelzeed", "nexttrip", "mushroom"], "feeds": [], "excluded": []}
CONFIG = load_config()
# แหล่งข้อมูล = โมดูลใน sources/ ที่เปิดไว้ใน sources.json (enabled) + ฟีดที่ตั้งค่าไว้ (feeds) — เพิ่ม/ปิดแหล่งโดยแก้ sources.json ไม่ต้องแก้ไฟล์นี้
SOURCES = ["sources." + k for k in CONFIG.get("enabled", [])] + ["feed:" + f["id"] for f in CONFIG.get("feeds", []) if f.get("enabled", True)]
def source_handle(m):
    """คืน (id, โมดูล/ออบเจ็กต์ที่มี fetch() และ META)  m = "sources.x" | "feed:id" | dict (ค่าตั้งค่าฟีดที่มาจากฐานข้อมูล/หน้าจัดการ)"""
    if isinstance(m, dict):
        from sources import feed; return m["id"], feed.make(m)
    if m.startswith("feed:"):
        from sources import feed
        cfg = next(f for f in CONFIG.get("feeds", []) if f["id"] == m[5:]); fd = feed.make(cfg); return cfg["id"], fd
    return m.split(".")[-1], importlib.import_module(m)
REGIONS = {
    "เอเชียตะวันออก": ["ญี่ปุ่น", "เกาหลี", "จีน", "ไต้หวัน", "ฮ่องกง", "มาเก๊า", "มองโกเลีย"],
    "เอเชียตะวันออกเฉียงใต้": ["เวียดนาม", "สิงคโปร์", "มาเลเซีย", "อินโดนีเซีย", "บาหลี", "ฟิลิปปินส์", "กัมพูชา", "ลาว", "เมียนมา", "พม่า", "บรูไน"],
    "เอเชียใต้/กลาง": ["อินเดีย", "เนปาล", "ภูฏาน", "ศรีลังกา", "มัลดีฟส์", "อุซเบกิสถาน", "คาซัคสถาน", "คีร์กีซสถาน", "จอร์เจีย", "อาเซอร์ไบจาน", "อาร์เมเนีย", "เอเชียกลาง"],
    "ตะวันออกกลาง/แอฟริกา": ["ตุรกี", "ดูไบ", "อียิปต์", "จอร์แดน", "อิสราเอล", "โมร็อกโก", "แอฟริกา", "แอฟริกาใต้", "ทูนิเซีย", "เคนยา", "แทนซาเนีย"],
    "ยุโรป": ["ยุโรป", "อิตาลี", "ฝรั่งเศส", "สวิตเซอร์แลนด์", "ออสเตรีย", "เยอรมนี", "อังกฤษ", "สเปน", "โปรตุเกส", "เนเธอร์แลนด์", "เบลเยียม", "เช็ก", "ฮังการี", "ไอซ์แลนด์", "นอร์เวย์", "ฟินแลนด์", "สวีเดน", "เดนมาร์ก", "กรีซ", "โครเอเชีย", "รัสเซีย", "โปแลนด์", "บอลข่าน", "ยุโรปตะวันออก", "เบเนลักซ์", "สกอตแลนด์", "ไอร์แลนด์", "ลัตเวีย", "เอสโตเนีย", "แอลเบเนีย", "บัลแกเรีย", "กรีนแลนด์"],
    "อเมริกา/โอเชียเนีย": ["อเมริกา", "แคนาดา", "ออสเตรเลีย", "นิวซีแลนด์", "บราซิล", "อาร์เจนตินา", "เปรู", "ชิลี", "เม็กซิโก", "คิวบา"],
    "ในประเทศไทย": ["ไทย", "เที่ยวไทย"],
}
def region_of(c):
    for r, cs in REGIONS.items():
        if c in cs: return r
    return "อื่น ๆ"

ALIAS = {"เกาหลีใต้": "เกาหลี", "ตุรเคีย": "ตุรกี", "ตุรกีย์": "ตุรกี", "สหรัฐอเมริกา": "อเมริกา", "สหรัฐอาหรับเอมิเรตส์": "ดูไบ", "โมรอคโค": "โมร็อกโก", "เวียดนามกลาง": "เวียดนาม",
         "เวียดนามเหนือ": "เวียดนาม", "เวียดนามใต้": "เวียดนาม", "สาธารณรัฐเช็ก": "เช็ก", "พม่า": "เมียนมา", "ฮ่องกง มาเก๊า": "ฮ่องกง"}
CITIES = {"ญี่ปุ่น": ["โตเกียว", "โอซาก้า", "เกียวโต", "ฮอกไกโด", "ฟุกุโอกะ", "นาโกย่า", "ฟูจิ", "ชิราคาวา", "โอกินาว่า", "ซัปโปโร", "คิวชู", "โทยามะ", "ทาคายาม่า", "เซนได", "ฮิโรชิม่า", "นารา"],
          "เกาหลี": ["โซล", "ปูซาน", "เชจู", "เกาหลี", "เอเวอร์แลนด์"], "ไต้หวัน": ["ไทเป", "ไทจง", "ไถจง", "เกาสง", "อาลีซัน", "ไต้หวัน"],
          "เวียดนาม": ["ฮานอย", "ดานัง", "ฟูก๊วก", "ซาปา", "ฮอยอัน", "นาตรัง", "ดาลัด", "ฮาลอง", "โฮจิมินห์", "บานาฮิลล์"],
          "จีน": ["เฉิงตู", "ฉงชิ่ง", "ฮาร์บิน", "ฮาร์บิ้น", "คุนหมิง", "ปักกิ่ง", "เซี่ยงไฮ้", "จางเจียเจี้ย", "ฉางชา", "กุ้ยหลิน", "ซีอาน", "ชิงเต่า", "หางโจว", "ลี่เจียง", "ต้าหลี่", "กวางโจว", "เซินเจิ้น", "จิ่วจ้าย", "ซินเจียง", "อี๋ชาง", "ไห่หนาน", "ซานย่า"],
          "ฮ่องกง": ["ฮ่องกง"], "มาเก๊า": ["มาเก๊า"], "สิงคโปร์": ["สิงคโปร์"], "มาเลเซีย": ["มาเลเซีย", "กัวลาลัมเปอร์", "ปีนัง"], "อินโดนีเซีย": ["บาหลี", "จาการ์ตา"],
          "ยุโรป": ["ยุโรป", "สวิส", "อิตาลี", "ฝรั่งเศส", "ปารีส", "เยอรมัน", "อังกฤษ", "ลอนดอน", "สเปน", "ออสเตรีย", "เนเธอร์แลนด์", "ไอซ์แลนด์", "นอร์เวย์", "ฟินแลนด์", "รัสเซีย", "กรีซ", "โครเอเชีย"],
          "ตุรกี": ["ตุรกี", "อิสตันบูล"], "อินเดีย": ["อินเดีย", "ราชสถาน"], "จอร์เจีย": ["จอร์เจีย"], "อียิปต์": ["อียิปต์"], "ไทย": ["ในประเทศ", "เที่ยวไทย"]}
AMBIG = {"เช็ก", "ไทย", "ลาว", "ชิลี", "เปรู"}
ALIAS.update(CONFIG.get("country_aliases", {}))
KNOWN = sorted({c for cs in REGIONS.values() for c in cs} | set(CITIES), key=len, reverse=True)

def clean_country(s):
    s = (s or "").replace("ทัวร์", "").strip()
    return s or "ไม่ระบุ"

def canon_country(raw, title=""):
    raw = clean_country(raw)
    if raw in ALIAS: raw = ALIAS[raw]
    for k in KNOWN:
        if raw == k or (raw.startswith(k) and k not in AMBIG): return k
    hay = (raw + " " + (title or ""))
    m = re.match(r"\s*ทัวร์\s*(\S+)", title or "")
    if m:
        w = ALIAS.get(m.group(1), m.group(1))
        for k in KNOWN:
            if w == k or (w.startswith(k) and k not in AMBIG): return k
    for c, kws in CITIES.items():
        if any(k in hay for k in kws): return c
    for k in KNOWN:
        if len(k) >= 3 and k not in AMBIG and k in hay: return k
    return raw if raw != "ไม่ระบุ" else "อื่น ๆ"

def urgency(days):
    return "ด่วน ≤7 วัน" if days <= 7 else "≤14 วัน" if days <= 14 else "≤30 วัน" if days <= 30 else "≤60 วัน" if days <= 60 else "ล่วงหน้า"
def band(p):
    return "<10,000" if p < 10000 else "10,000-19,999" if p < 20000 else "20,000-39,999" if p < 40000 else "40,000-79,999" if p < 80000 else "80,000+"

def score(dep, days_left):
    disc = dep["discount"]
    s = min(disc, 45)
    s += 25 if days_left <= 7 else 15 if days_left <= 14 else 8 if days_left <= 30 else 0
    s += {"low": 10, "almost_full": 15}.get(dep.get("seat"), 0)
    if dep["fire"]: s += 20
    return min(s, 100)

SCHEMA_VERSION = 2

def days_bucket(n):
    return "?" if not n else "1-3" if n <= 3 else "4-5" if n <= 5 else "6-7" if n <= 7 else "8+"

def normalize(raw, today):
    """ปรับรูปแบบเท่านั้น: ไม่แก้ราคา/วันที่ต้นฉบับ  ตัดเฉพาะรอบที่ผ่านมาแล้ว (นับไว้ใน stats) และไม่ตัดรอบ 'เต็ม' (เก็บไว้ให้ปฏิทิน)"""
    programs, stats = [], {"departures_raw": 0, "past_dropped": 0, "unparsable_dropped": 0, "programs_without_departures": 0}
    for p in raw:
        country = canon_country(p.get("country_th") or p.get("country"), p.get("title") or p.get("page_title") or "")
        prog = {"key": f'{p["source"]}:{p["id"]}', "source": p["source"], "id": p["id"], "url": p["url"], "title": (p.get("title") or "")[:160],
                "country": country, "region": region_of(country), "destination": (clean_country(p.get("destination") or p.get("dest_list") or "") if (p.get("destination") or p.get("dest_list")) else ""), "code": p.get("code"),
                "days": p.get("days"), "nights": p.get("nights"), "airline": p.get("airline"), "direct": bool(p.get("direct")),
                "no_shop": bool(p.get("no_shop")), "highlights": p.get("highlights", ""), "perks": p.get("perks", ""),
                "image": (p.get("image") if str(p.get("image") or "").startswith("https://") else None), "thumb": None, "hotels": p.get("hotels") or ([p["hotel_note"]] if p.get("hotel_note") else []), "max_discount": p.get("max_discount", 0)}
        if prog["image"]:
            try: from sources import common as _C; prog["thumb"] = _C.thumb_url(prog["image"])
            except Exception: pass
        ds = []
        for d in p.get("departures", []):
            stats["departures_raw"] += 1
            try: sd = date.fromisoformat(d["start"])
            except Exception: stats["unparsable_dropped"] += 1; continue
            dl = (sd - today).days
            if dl < 0: stats["past_dropped"] += 1; continue
            old = d.get("adult_old"); price = d["adult"]
            disc = round((1 - price / old) * 100) if old and old > price else 0
            x = {"start": d["start"], "end": d["end"], "days_left": dl, "price": price, "price_old": old if disc else None, "discount": disc,
                 "fire": (disc >= 20 and dl <= 60) or (bool(d.get("fire")) and disc >= 10 and dl <= 60), "seat": d.get("seat"),
                 "child": d.get("child"), "holiday_days": d.get("holiday_days", 0), "seats_left": d.get("seats_left")}
            x["score"] = score(x, dl); x["urgency"] = urgency(dl); x["band"] = band(price)
            if old and old <= price: x["raw_old"] = old          # เก็บค่าต้นฉบับที่ขัดแย้งไว้ ไม่ทิ้ง
            ds.append(x)
        if not ds: stats["programs_without_departures"] += 1; continue
        ds.sort(key=lambda x: (x["start"], x["price"]))
        prog["departures"] = ds
        live = [x for x in ds if x["seat"] != "full"] or ds
        fires = [x for x in live if x["fire"]]
        best = max(fires or live, key=lambda x: x["score"])
        prog.update(best_price=min(x["price"] for x in (fires or live)), best_discount=max(x["discount"] for x in ds), score=best["score"],
                    is_fire=bool(fires), next_start=live[0]["start"], next_days_left=live[0]["days_left"], urgency=urgency((fires or live)[0]["days_left"]),
                    band=band(min(x["price"] for x in (fires or live))), fire_count=len(fires))
        programs.append(prog)
    programs.sort(key=lambda x: (-x["is_fire"], -x["score"]))
    return programs, stats

# ---------------------------------------------------------------- ข้อมูลถูกต้อง: ตรวจ/ติดธง (ไม่ลบ ไม่แก้ค่า)
def audit(programs):
    """แยก 'ไม่สมบูรณ์' (ขาดข้อมูลเสริม) ออกจาก 'ผิดจริง' (ค่าขัดแย้ง/เป็นไปไม่ได้) และ 'ซ้ำ' (ไม่ลบ แค่ติดธง dup)"""
    inc = {}; invalid = {}; dup = 0; dup_groups = 0; examples = {}
    def add(d, k, key=None):
        d[k] = d.get(k, 0) + 1
        if key and len(examples.setdefault(k, [])) < 5: examples[k].append(key)
    for p in programs:
        for f, lab in (("code", "ไม่มีรหัสทัวร์"), ("airline", "ไม่มีสายการบิน"), ("destination", "ไม่มีจุดหมาย"), ("days", "ไม่มีจำนวนวัน"), ("highlights", "ไม่มีไฮไลท์")):
            if not p.get(f): add(inc, lab)
        seen = {}
        for d in p["departures"]:
            fl = []
            if d["price"] <= 0 or d["price"] > 500000: fl.append("price_out_of_range"); add(invalid, "ราคานอกช่วงที่เป็นไปได้", p["key"])
            if d["end"] < d["start"]: fl.append("end_before_start"); add(invalid, "วันกลับก่อนวันไป (ตามที่เว็บต้นทางแสดง)", p["key"])
            if d.get("raw_old"): fl.append("old_price_not_higher"); add(invalid, "ราคาเดิมไม่สูงกว่าราคาปัจจุบัน (ไม่นับเป็นส่วนลด)", p["key"])
            sl = d.get("seats_left")
            if d["seat"] == "full" and sl not in (None, 0): fl.append("seat_conflict"); add(invalid, "สถานะเต็มแต่ยังมีจำนวนที่นั่ง", p["key"])
            if sl is None: add(inc, "ไม่ทราบจำนวนที่นั่ง (รายรอบ)")
            k = (d["start"], d["end"], d["price"], d["price_old"])
            if k in seen:
                d["dup"] = 1; dup += 1
                if not seen[k]: seen[k] = True; dup_groups += 1
            else: seen[k] = False
            if fl: d["flags"] = fl
    return {"incomplete": inc, "invalid": invalid, "duplicate_departure_rows": dup, "duplicate_groups": dup_groups, "examples": examples}

# ---------------------------------------------------------------- จัดอันดับความคุ้มค่า (เกณฑ์ชัดเจน อธิบายได้)
import bisect, statistics
W = {"discount": 40, "price": 25, "urgency": 15, "scarcity": 10, "completeness": 10}
def rank_deals(programs):
    """Deal Score 0-100 = ส่วนลด(40) + ราคาเทียบกลุ่ม(25) + ใกล้วันเดินทาง(15) + ที่นั่งใกล้เต็ม(10) + ความครบของข้อมูล(10)
    กลุ่มเทียบราคา = ประเทศเดียวกัน + ช่วงจำนวนวันเดียวกัน (ต้องมีอย่างน้อย 8 รอบ ไม่งั้นให้คะแนนกลาง และลดความมั่นใจ)"""
    groups = {}
    for p in programs:
        for d in p["departures"]:
            if d["seat"] != "full" and not d.get("dup"): groups.setdefault((p["country"], days_bucket(p["days"])), []).append(d["price"])
    for g in groups.values(): g.sort()
    flagged = 0
    for p in programs:
        gk = (p["country"], days_bucket(p["days"])); g = groups.get(gk, []); n = len(g); med = statistics.median(g) if n else 0
        for d in p["departures"]:
            if d["seat"] == "full": d["sp"] = [0, 0, 0, 0, 0]; d["rank"] = 0; continue
            disc = round(min(d["discount"], 50) / 50 * W["discount"])
            if n >= 8:
                pct = bisect.bisect_left(g, d["price"]) / n            # 0 = ถูกสุดในกลุ่ม
                pr = round((1 - pct) * W["price"])
            else: pct, pr = 0.5, round(W["price"] / 2)
            dl = d["days_left"]; urg = 15 if dl <= 7 else 11 if dl <= 14 else 7 if dl <= 30 else 3 if dl <= 60 else 0
            sl = d.get("seats_left")
            sc = (10 if sl <= 3 else 6 if sl <= 6 else 3 if sl <= 10 else 0) if sl is not None and sl < 99 else {"almost_full": 8, "low": 5}.get(d["seat"], 0)
            comp = 2 * sum(1 for ok in (d["price_old"], sl is not None, p.get("airline"), p.get("days"), p.get("highlights")) if ok)
            d["sp"] = [disc, pr, urg, sc, comp]; d["rank"] = sum(d["sp"])
            b = []
            if n >= 8 and d["price"] == g[0]: b.append("cheapest")
            if d["discount"] >= 35: b.append("biggest_discount")
            if dl <= 14: b.append("last_minute")
            if (sl is not None and sl <= 5) or d["seat"] == "almost_full": b.append("almost_full")
            if n >= 8 and pct <= 0.25 and d["discount"] >= 15: b.append("best_value")
            if d["rank"] >= 70 and comp >= 6 and not d.get("flags"): b.append("recommended")
            if n >= 8 and med and d["price"] < 0.5 * med: b.append("price_check"); flagged += 1   # ราคาต่ำกว่ากึ่งกลางกลุ่มมาก: ให้ตรวจสอบ ไม่ใช่ข้อผิดพลาด
            if b: d["badges"] = b
        live = [d for d in p["departures"] if d["seat"] != "full"]
        p["rank"] = max((d["rank"] for d in live), default=0)
        p["badges"] = sorted({b for d in live for b in d.get("badges", [])})
        p["peer"] = {"group": f"{gk[0]} · {gk[1]} วัน", "n": n, "median": med}
    return {"weights": W, "groups": len(groups), "price_check": flagged}

# ---------------------------------------------------------------- จับคู่โปรแกรมคล้ายกันข้ามเว็บ (ไม่รวม/ไม่ลบต้นทาง เก็บเป็นความสัมพันธ์)
NOISE = re.compile(r"[0-9๐-๙]+|วัน|คืน|ทัวร์|บิน|สายการบิน|ราคา|พร้อม|ฟรี|เที่ยว|\(.*?\)|[^\w\u0E00-\u0E7F]+|[A-Za-z]{1,3}\b", re.I)
def grams(p):
    t = NOISE.sub("", (p.get("title") or "") + (p.get("highlights") or "") + (p.get("destination") or ""))
    return {t[i:i + 3] for i in range(len(t) - 2)}
def match_programs(programs, min_conf=0.5, top=6):
    G = {p["key"]: grams(p) for p in programs}; by = {p["key"]: p for p in programs}
    idx = {}
    for p in programs:
        for d in {x["start"] for x in p["departures"] if x["seat"] != "full"}: idx.setdefault((p["country"], d), []).append(p["key"])
    res = {}
    for p in programs:
        cand = {}
        for d in {x["start"] for x in p["departures"] if x["seat"] != "full"}:
            for k in idx.get((p["country"], d), []):
                if by[k]["source"] != p["source"]: cand.setdefault(k, set()).add(d)
        ds_a = {x["start"] for x in p["departures"] if x["seat"] != "full"}
        for k, shared in cand.items():
            q = by[k]; ga, gb = G[p["key"]], G[k]
            text = len(ga & gb) / len(ga | gb) if ga and gb else 0
            ds_b = {x["start"] for x in q["departures"] if x["seat"] != "full"}
            dates = len(shared) / min(len(ds_a), len(ds_b))
            dm = 1.0 if p["days"] and q["days"] and p["days"] == q["days"] else 0.0 if p["days"] and q["days"] else 0.4
            al = 0.4
            if p.get("airline") and q.get("airline"):
                a, b = re.sub(r"\W", "", p["airline"].lower()), re.sub(r"\W", "", q["airline"].lower()); al = 1.0 if a == b or a in b or b in a else 0.0
            conf = 0.45 * text + 0.25 * dates + 0.15 * dm + 0.15 * al
            if p["days"] and q["days"] and p["days"] != q["days"]: conf *= 0.6
            if conf >= min_conf: res.setdefault(p["key"], []).append({"key": k, "conf": round(conf, 2), "why": {"text": round(text, 2), "dates": round(dates, 2), "days": dm, "airline": al, "shared_dates": len(shared)}})
    for k in res: res[k] = sorted(res[k], key=lambda m: -m["conf"])[:top]
    return res

def diff(old, new):
    """เทียบรอบก่อนหน้า: ดีลใหม่ / ราคาลด / ราคาขึ้น / หายไป"""
    def flat(ps):  # รอบเดียวกันอาจมีหลายแถว (คนละเที่ยวบิน/โรงแรม) -> เทียบที่ราคาต่ำสุด
        o = {}
        for p in ps:
            for d in p["departures"]:
                k = f'{p["key"]}|{d["start"]}'
                if d["fire"] and (k not in o or d["price"] < o[k][1]["price"]): o[k] = (p, d)
        return o
    a, b = flat(old), flat(new); ev = []
    for k, (p, d) in b.items():
        if k not in a: ev.append({"type": "new", "title": p["title"], "country": p["country"], "source": p["source"], "start": d["start"], "price": d["price"], "url": p["url"]})
        elif d["price"] < a[k][1]["price"]: ev.append({"type": "drop", "title": p["title"], "country": p["country"], "source": p["source"], "start": d["start"], "price": d["price"], "was": a[k][1]["price"], "url": p["url"]})
        elif d["price"] > a[k][1]["price"]: ev.append({"type": "rise", "title": p["title"], "country": p["country"], "source": p["source"], "start": d["start"], "price": d["price"], "was": a[k][1]["price"], "url": p["url"]})
    for k, (p, d) in a.items():
        if k not in b: ev.append({"type": "gone", "title": p["title"], "country": p["country"], "source": p["source"], "start": d["start"], "price": d["price"], "url": p["url"]})
    return ev


# ---------------------------------------------------------------- สรุปการอัปเดต: รอบนี้มีอะไรเพิ่ม/หาย/เปลี่ยนเท่าไหร่ (เทียบกับรอบก่อน)
def dep_index(progs):
    """ดัชนีรอบเดินทาง = (โปรแกรม, วันออกเดินทาง) -> ข้อมูลของแถวที่ราคาต่ำสุด (รอบเดียวกันอาจมีหลายตัวเลือกราคา)"""
    idx = {}
    for p in progs:
        for d in p["departures"]:
            if d.get("dup"): continue
            k = (p["key"], d["start"])
            if k not in idx or d["price"] < idx[k]["price"]: idx[k] = {"price": d["price"], "price_old": d["price_old"], "fire": d["fire"], "seat": d["seat"], "source": p["source"]}
    return idx

def summarize(prev, new, status, ts, prev_ts=None, seconds=None, today=None):
    today = (today or date.today()).isoformat(); first = not prev
    P = {p["key"]: p for p in prev or []}; N = {p["key"]: p for p in new}
    ip, inw = dep_index(prev or []), dep_index(new)
    new_prog = [k for k in N if k not in P]; gone_prog = [k for k in P if k not in N]
    dep_new = [k for k in inw if k not in ip and k[0] not in new_prog]
    dep_gone = [k for k in ip if k not in inw and k[0] not in gone_prog]
    departed = [k for k in dep_gone if k[1] < today]; closed = [k for k in dep_gone if k[1] >= today]
    drops = [(k, ip[k]["price"], inw[k]["price"]) for k in inw if k in ip and inw[k]["price"] < ip[k]["price"]]
    rises = [(k, ip[k]["price"], inw[k]["price"]) for k in inw if k in ip and inw[k]["price"] > ip[k]["price"]]
    fire_new = [k for k in inw if inw[k]["fire"] and (k not in ip or not ip[k]["fire"])]
    now_full = [k for k in inw if inw[k]["seat"] == "full" and k in ip and ip[k]["seat"] != "full"]
    by = {}
    def bump(src, f, n=1): by.setdefault(src, {}).setdefault(f, 0); by[src][f] += n
    for k in new_prog: bump(N[k]["source"], "programs_new")
    for k in gone_prog: bump(P[k]["source"], "programs_gone")
    for k in dep_new: bump(inw[k]["source"], "departures_new")
    for k, a, b in drops: bump(inw[k]["source"], "price_drops")
    for k, a, b in rises: bump(inw[k]["source"], "price_rises")
    for k in fire_new: bump(inw[k]["source"], "fire_new")
    def best(p):
        l = [d["price"] for d in p["departures"] if d["seat"] != "full"] or [d["price"] for d in p["departures"]]; return min(l) if l else None
    c = {"programs_new": len(new_prog), "programs_gone": len(gone_prog), "departures_new": len(dep_new), "departures_closed": len(closed), "departures_departed": len(departed),
         "price_drops": len(drops), "price_rises": len(rises), "fire_new": len(fire_new), "now_full": len(now_full)}
    drops.sort(key=lambda x: (x[2] - x[1]) / x[1])
    return {"ts": ts, "prev_ts": prev_ts, "seconds": seconds, "first": first, "changed": (not first) and any(c.values()), "counts": c,
            "totals": {"programs": len(new), "departures": sum(len(p["departures"]) for p in new), "fire_programs": sum(1 for p in new if p["is_fire"])},
            "totals_prev": None if first else {"programs": len(prev), "departures": sum(len(p["departures"]) for p in prev), "fire_programs": sum(1 for p in prev if p["is_fire"])},
            "by_source": by, "sources_ok": {k: v.get("ok") for k, v in status.items()},
            "samples": {"programs_new": [{"title": N[k]["title"][:80], "source": N[k]["source"], "country": N[k]["country"], "price": best(N[k]), "url": N[k]["url"], "key": k} for k in new_prog[:6]],
                        "price_drops": [{"title": N[k[0]]["title"][:80], "source": N[k[0]]["source"], "start": k[1], "was": a, "now": b, "url": N[k[0]]["url"], "key": k[0]} for k, a, b in drops[:6]],
                        "programs_gone": [{"title": P[k]["title"][:80], "source": P[k]["source"], "url": P[k]["url"]} for k in gone_prog[:4]]}}

def set_ttl(list_ttl, detail_ttl):
    """ปรับอายุแคชของทุกแหล่งชั่วคราว (ใช้ตอนกด Update เอง: หน้ารายการดึงใหม่ทันที หน้ารายละเอียดอายุ ≤30 นาที) คืนค่าเดิมให้เรียกกลับ"""
    import sources.common as C
    mods = [C] + [importlib.import_module(m) for m in SOURCES]; old = []
    for m in mods:
        old.append((m, getattr(m, "LIST_TTL", None), getattr(m, "DETAIL_TTL", None)))
        if hasattr(m, "LIST_TTL"): m.LIST_TTL = list_ttl
        if hasattr(m, "DETAIL_TTL"): m.DETAIL_TTL = detail_ttl
    return old
def restore_ttl(old):
    for m, a, b in old:
        if a is not None: m.LIST_TTL = a
        if b is not None: m.DETAIL_TTL = b

def run(log=print, force=False, prev=None, extra=None):
    today = date.today(); raw, status = [], {}
    old_ttl = set_ttl(0, 1800) if force else None
    try:
        from sources import validate
        budget = int(os.environ.get("SOURCE_BUDGET", CONFIG.get("budget_seconds", 1200)))
        for m in list(SOURCES) + list(extra or []):
            t0 = time.time(); box = {}
            try: name, mod = source_handle(m)
            except Exception as e: name = (m.get("id") if isinstance(m, dict) else m.split(":")[-1].split(".")[-1]); status[name] = {"ok": False, "error": "โหลดแหล่งไม่ได้: " + str(e)[:160]}; log(f"source {name} cannot load: {e}"); continue
            meta = getattr(mod, "META", None) or {}; nm = meta.get("name") or name; log(f"source {name}: start")
            def work(mod=mod, box=box):
                try: box["r"] = mod.fetch()
                except Exception as e: box["e"] = e
            th = threading.Thread(target=work, daemon=True); th.start(); th.join(budget)
            if th.is_alive():                                    # แหล่งค้างเกินงบเวลา: ข้ามไปแหล่งถัดไป (เธรดที่ค้างเป็น daemon ไม่ขวางการทำงาน)
                status[name] = {"ok": False, "name": nm, "error": f"เกินเวลา {budget} วินาที"}; log(f"source {name} timed out after {budget}s")
            elif "e" in box: status[name] = {"ok": False, "name": nm, "error": str(box["e"])[:200]}; log(f"source {name} failed: {box['e']}")
            else:
                r, rep = validate.clean(box["r"], name)           # กันข้อมูลผิดรูปแบบ (โดยเฉพาะจากแหล่งที่เพิ่มทีหลัง) พร้อมรายงานเหตุผล ไม่หายเงียบ
                raw += r; status[name] = {"ok": True, "name": nm, "programs": len(r), "seconds": round(time.time() - t0, 1)}; log(f"source {name}: {len(r)} programs in {time.time() - t0:.0f}s")
                if rep["rejected"] or rep["departures_rejected"]: status[name]["validation"] = {k: rep[k] for k in ("programs_in", "rejected", "departures_rejected", "reasons", "examples")}; log(f"source {name}: validation rejected {rep['rejected']} programs, {rep['departures_rejected']} departures")
                if r and len(r) < 0.5 * max(1, rep["programs_in"]): status[name]["ok"] = False; status[name]["error"] = f"ข้อมูลไม่ผ่านตรวจ {rep['rejected']}/{rep['programs_in']} โปรแกรม"
    finally:
        if old_ttl: restore_ttl(old_ttl)
    progs, nstats = normalize(raw, today)
    # ป้องกันข้อมูลหายเงียบ ๆ: แหล่งที่ล้มเหลว หรือคืนโปรแกรมน้อยกว่า 30% ของรอบก่อน → ใช้ข้อมูลรอบก่อนของแหล่งนั้นต่อ (ตัดรอบที่ผ่านไปแล้ว) และติดป้าย stale
    if prev:
        cur = {}; [cur.__setitem__(p["source"], cur.get(p["source"], 0) + 1) for p in progs]
        old_by = {}; [old_by.setdefault(p["source"], []).append(p) for p in prev]
        today_s = today.isoformat(); carried = []
        for name, st in status.items():
            src = st.get("name") if st.get("name") in old_by else (next((p["source"] for p in old_by.get(name, [])[:1]), None) or next((k for k in old_by if k.lower().replace(" ", "").startswith(name)), None))
            if not src: continue
            n_old, n_new = len(old_by[src]), cur.get(src, 0)
            if (not st.get("ok")) or n_new < 0.3 * n_old:
                keep = []; have = {x["key"] for x in progs}
                for p in old_by[src]:
                    if p["key"] in have: continue                       # โปรแกรมที่ได้ข้อมูลใหม่แล้วไม่ต้องใช้ของเก่า
                    ds = [d for d in p["departures"] if d["start"] >= today_s]
                    if ds: q = dict(p); q["departures"] = ds; q["stale"] = True; keep.append(q)
                progs += keep; carried.append(src)
                st["ok"] = False; st["stale"] = True; st["error"] = ((st["error"] + " · ") if st.get("error") else "") + f"ได้ {n_new} โปรแกรม (รอบก่อน {n_old}) — ใช้ข้อมูลรอบก่อนแทน"
                log(f"source {name}: carry-over {len(keep)} programs from previous run ({st['error']})")
        if carried: progs.sort(key=lambda x: (-x["is_fire"], -x["score"]))
    q = audit(progs); q["normalize"] = nstats; q["ranking"] = rank_deals(progs)
    q["sources_meta"] = []
    for m in list(SOURCES) + list(extra or []):
        try: nid, mod = source_handle(m); q["sources_meta"].append({**(getattr(mod, "META", None) or {"id": nid, "name": nid}), "id": nid})
        except Exception: pass
    q["excluded"] = CONFIG.get("excluded", [])
    matches = match_programs(progs); q["matched_programs"] = len(matches)
    for name, s in status.items(): s["fire"] = sum(1 for p in progs if p["source"].lower().replace(" ", "").startswith(name) and p["is_fire"])
    return progs, status, matches, q
