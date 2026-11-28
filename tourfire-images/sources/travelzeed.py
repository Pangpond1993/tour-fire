"""Travelzeed — หน้า /fire (โหลดเพิ่มผ่าน /fire/load_more) + หน้ารายละเอียดทุกโปรแกรม (ตารางรอบเดินทาง/ราคาเดิม/ราคาใหม่/สถานะ)"""
import re, concurrent.futures as cf
from . import common as C

META = {"id": "travelzeed", "name": "Travelzeed", "site": "https://www.travelzeed.com", "kind": "scraper",
        "coverage": "หน้า /fire + โหลดเพิ่มทั้งหมด + หน้ารายละเอียดทุกโปรแกรม (ตารางรอบ ราคาเดิม/ใหม่ สถานะ จอง/เต็ม)"}

BASE = "https://www.travelzeed.com"

def cards(h):
    out = []
    for c in h.split('<div class="tour-card">')[1:]:
        m = re.search(r'href="(https://www\.travelzeed\.com/tour/detail/(\d+))"', c)
        if not m: continue
        t = C.txt(c)
        d = {"id": m.group(2), "url": m.group(1)}
        mm = re.search(r'aria-label="([^"]+)"', c); d["title"] = C.txt(mm.group(1)) if mm else ""
        mm = re.search(r"รหัสทัวร์ (\S+)", t); d["code"] = mm.group(1) if mm else None
        mm = re.search(r"จำนวนวัน (\d+) วัน (\d+) คืน", t)
        if mm: d["days"], d["nights"] = int(mm.group(1)), int(mm.group(2))
        mm = re.search(r'class="oldPrice">([\d,]+)', c); d["price_old"] = C.num(mm.group(1)) if mm else None
        mm = re.search(r'class="defaultPrice[^"]*">([\d,]+)', c); d["price"] = C.num(mm.group(1)) if mm else None
        d["no_shop"] = "ไม่เข้าร้านรัฐบาล" in t or "ไม่ลงร้าน" in t
        d["fire_tag"] = "โปรไฟไหม้" in t
        mm = re.search(r"โรงแรม (\d) ดาว", t); d["hotel_note"] = f"โรงแรม {mm.group(1)} ดาว" if mm else None
        out.append(d)
    return out

def detail(h):
    d = {}
    p = C.piped(h)
    mm = re.search(r"\|โปรแกรมทัวร์\|(ทัวร์[^|]+?) ?\|", p); d["country_th"] = mm.group(1).strip() if mm else None
    mm = re.search(r"<title>(.*?)</title>", h, re.S); d["page_title"] = C.txt(mm.group(1)) if mm else ""
    mm = re.search(r"\((?:ลงร้าน|ไม่ลงร้าน)\)", d["page_title"]); d["no_shop"] = "ไม่ลงร้าน" in d["page_title"]
    mm = re.search(r"ไฮไลท์ : \|([^|]+)", p); d["highlights"] = mm.group(1)[:220] if mm else ""
    mm = re.search(r"ไฟล์ทไป\|([A-Z0-9]{2}) ?\d+", p); d["flight_code"] = mm.group(1) if mm else None
    mm = re.search(r"\(([^()]*(?:Airways|Airlines|Air|Jet|Thai|การบิน)[^()]*)\)", d["page_title"]); d["airline"] = mm.group(1).strip() if mm else None
    d["direct"] = bool(re.search(r"บินตรง", p))
    i = p.find("วันเดินทาง|ราคา (฿)|")
    deps = []
    pat = re.compile(r"(\d{1,2}) (\S+) (\d{2}) - (\d{1,2}) (\S+) (\d{2})\|([\d,]+)\|(?:([\d,]+)\|)?(เต็ม|จอง)\|")
    for m in pat.finditer(p[i:] if i >= 0 else ""):
        d1, m1, y1, d2, m2, y2, a, b, st = m.groups()
        if m1 not in C.TH_MON or m2 not in C.TH_MON: continue
        old, now = (C.num(a), C.num(b)) if b else (None, C.num(a))
        s, e = C.th_date(d1, m1, y1), C.th_date(d2, m2, y2)
        deps.append({"start": s.isoformat(), "end": e.isoformat(), "adult": now, "adult_old": old if old and old > now else None,
                     "seat": "full" if st == "เต็ม" else "available", "fire": bool(old and old > now)})
    d["departures"] = deps; d["image"] = C.og_image(h)
    return d

def fetch():
    items, seen = [], set()
    h = C.get(BASE + "/fire", ttl=C.LIST_TTL, tag="zeed")
    total = int((re.search(r'id="count_product_list"|value="(\d+)" id="count_product_list"', h) and re.search(r'value="(\d+)" id="count_product_list"', h).group(1)) or 0)
    pages = [h]; off = 10
    while off < max(total, 10) and off < 1200:
        g = C.get(f"{BASE}/fire/load_more?offset={off}&limit=10", ttl=C.LIST_TTL, tag="zeed", headers={"X-Requested-With": "XMLHttpRequest"})
        if not g: break
        pages.append(g); off += 10
    for pg in pages:
        for c in cards(pg):
            if c["id"] not in seen: seen.add(c["id"]); items.append(c)
    def one(it): return detail(C.get(it["url"], ttl=C.DETAIL_TTL, tag="zeed"))
    with cf.ThreadPoolExecutor(4) as ex:
        for it, d in zip(items, ex.map(one, items)):
            it.update({k: v for k, v in d.items() if v not in (None, "", [])})
            it["source"] = "Travelzeed"
            pt = re.sub(r"\s*\|\s*TravelZeed\.com.*$", "", it.get("page_title", "")); pt = re.sub(r"\s*ราคา [\d,]+ บาท\s*$", "", pt)
            if pt: it["title"] = pt
            m = re.match(r"ทัวร์(\S+)", it.get("title", "")); it["country_th"] = m.group(1) if m else ""
            it["airline"] = it.get("airline") or (re.search(r"\(([^()]*(?:Airways|Airlines|Air|Jet|Thai|การบิน)[^()]*)\)", pt) or [None, None])[1]
    for it in items: it["max_discount"] = max([round((1 - x["adult"] / x["adult_old"]) * 100) for x in it.get("departures", []) if x["adult_old"]] or [0])
    return [i for i in items if i.get("departures")]

if __name__ == "__main__":
    import json, sys; r = fetch(); print(len(r), sum(len(p["departures"]) for p in r)); print(json.dumps(r[0], ensure_ascii=False, indent=1)[:1100])
