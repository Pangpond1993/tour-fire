"""Mushroom Travel — หน้ารายการ /tour/outbound และรายประเทศ เรียงตาม 'ช่วงเวลา' (ออกเดินทางใกล้สุดก่อน) + ราคา + ยอดนิยม
หมายเหตุ: เว็บแสดงรายการละ 10 โปรแกรมและไม่เปิดหน้าถัดไปให้ดึง จึงครอบคลุมเฉพาะ 10 อันดับแรกของแต่ละหน้า/การเรียง"""
import re
from collections import OrderedDict
from datetime import date
import concurrent.futures as cf
from . import common as C

META = {"id": "mushroom", "name": "Mushroom Travel", "site": "https://www.mushroomtravel.com", "kind": "scraper",
        "coverage": "บางส่วนเท่านั้น: เว็บแสดงรายการละ 10 โปรแกรมและไม่เปิดหน้าถัดไป จึงได้เฉพาะ 10 อันดับแรกต่อหน้า/การเรียง"}

BASE = "https://www.mushroomtravel.com"
SORTS = ["periodlowtohight", "price", "mostpopular"]

def parse_periods(p, today):
    p = p.split("ทัวร์ที่เต็มแล้ว")[0]
    toks = [t.strip() for t in p.split("|") if t.strip()]
    deps, mon, i = [], None, 0
    while i < len(toks):
        t = toks[i]
        if t in C.TH_MON: mon = C.TH_MON[t]; i += 1; continue
        m = re.fullmatch(r"([\d,]+) ฿", t)
        if m and i + 1 < len(toks) and mon:
            r = re.fullmatch(r"(\d{1,2})-(\d{1,2})", toks[i + 1])
            if r:
                try:
                    s = C.infer_year(int(r.group(1)), mon, today); e = date(s.year, s.month, int(r.group(2))) if int(r.group(2)) >= s.day else None
                    if e is None:
                        em = s.month % 12 + 1; e = date(s.year + (1 if em == 1 else 0), em, int(r.group(2)))
                    deps.append((s, e, C.num(m.group(1))))
                except ValueError: pass
                i += 2; continue
        i += 1
    return deps

def cards(h, today):
    out = []
    for c in h.split('<div class="tour-item ')[1:]:
        a = re.search(r'<h3 class="title">.*?href="([^"]+)">(.*?)</a>', c, re.S)
        code = re.search(r"<strong>(MUSH\d+)</strong>", c)
        if not (a and code): continue
        p = C.piped(c); title = C.txt(a.group(2))
        dn = re.search(r"(\d+)วัน (\d+)คืน", p); disc = re.search(r'price-discount">([\d,]+)', c)
        air = re.search(r'airline"?>.*?title="([^"]+)"', c, re.S)
        start_price = re.search(r"เหลือเริ่ม\|([\d,]+)", p); ctry = re.search(r"^ทัวร์(\S+)", title)
        deps = parse_periods(p, today)
        saving = C.num(disc.group(1)) if disc else 0
        out.append({"id": code.group(1), "url": a.group(1), "title": title, "country_th": ctry.group(1) if ctry else "", "days": int(dn.group(1)) if dn else None,
                    "nights": int(dn.group(2)) if dn else None, "airline": air.group(1) if air else None, "saving": saving,
                    "no_shop": "ไม่เข้าร้าน" in p or "ไม่ลงร้าน" in title, "direct": "บินตรง" in title,
                    "deps": deps, "fire_tag": bool(re.search(r"bestprice|ลดราคาพิเศษ", c))})
    return out

def fetch():
    today = date.today()
    h = C.get(BASE + "/tour/outbound", ttl=C.LIST_TTL, tag="mushroom")
    if "tour-item" not in h: raise RuntimeError("หน้ารายการ /tour/outbound ไม่ตอบข้อมูล (404/ว่าง)")
    slugs = list(dict.fromkeys(re.findall(r'href="https://www\.mushroomtravel\.com/tour/outbound/([a-z-]+)"', h)))
    urls = [f"/tour/outbound?sortby={s}" for s in SORTS] + [f"/tour/outbound/{g}?sortby={s}" for g in slugs for s in SORTS]
    with cf.ThreadPoolExecutor(4) as ex: pages = list(ex.map(lambda u: C.get(BASE + u, ttl=C.LIST_TTL, tag="mushroom"), urls))
    progs = OrderedDict()
    for pg in pages:
        for c in cards(pg, today):
            if c["id"] in progs: continue
            deps = []
            minp = min((x[2] for x in c["deps"]), default=0)
            for s, e, price in c["deps"]:
                old = price + c["saving"] if c["saving"] and price == minp else None   # ส่วนลดที่เว็บแสดงใช้กับราคาเริ่มต้นเท่านั้น
                deps.append({"start": s.isoformat(), "end": e.isoformat(), "adult": price, "adult_old": old, "seat": "available", "fire": bool(old)})
            if not deps: continue
            c.pop("deps"); c.pop("fire_tag"); c.pop("saving")
            c.update(source="Mushroom Travel", departures=deps)
            c["max_discount"] = max([round((1 - x["adult"] / x["adult_old"]) * 100) for x in deps if x["adult_old"]] or [0])
            progs[c["id"]] = c
    return list(progs.values())

if __name__ == "__main__":
    import json; r = fetch(); print(len(r), sum(len(p["departures"]) for p in r)); print(json.dumps(r[0], ensure_ascii=False, indent=1)[:1300])
