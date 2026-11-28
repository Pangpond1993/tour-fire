"""eTravelWay — หน้า /ทัวร์ไฟไหม้ (หน้าเดียวมีครบทุกรอบ) """
import re, html as H
from collections import OrderedDict
from datetime import date
from . import common as C

META = {"id": "etravelway", "name": "eTravelWay", "site": "https://www.etravelway.com", "kind": "scraper",
        "coverage": "หน้า “ทัวร์ไฟไหม้” หน้าเดียวที่มีทุกรอบ พร้อมจำนวนที่นั่งจริง · ลิงก์ต้นทางเป็นไฟล์โปรแกรม (PDF)"}

URL = "https://www.etravelway.com/%E0%B8%97%E0%B8%B1%E0%B8%A7%E0%B8%A3%E0%B9%8C%E0%B9%84%E0%B8%9F%E0%B9%84%E0%B8%AB%E0%B8%A1%E0%B9%89"
BASE = "https://www.etravelway.com"

def fetch():
    h = C.get(URL, ttl=C.LIST_TTL, tag="etravelway")
    progs = OrderedDict()
    for art in re.findall(r'<article class="fire-card".*?</article>', h, re.S):
        code = re.search(r"รหัสทัวร์ : <span[^>]*>([^<]+)</span>", art)
        title = re.search(r'<h2 class="fire-card-title"><a href="([^"]+)"[^>]*>(.*?)</a>', art, re.S)
        dt = re.search(r'(\d{1,2}) (\S+) (\d{2}) - (\d{1,2}) (\S+) (\d{2})', C.txt(art))
        sale = re.search(r'class="fire-sale">([\d,]+)', art); normal = re.search(r'class="fire-normal[^"]*"[^>]*>([\d,]+)', art)
        seat = re.search(r"เหลือ (\d+) ที่", art); country = re.search(r'data-country="([^"]*)"', art)
        if not (code and title and dt and sale and dt.group(2) in C.TH_MON and dt.group(5) in C.TH_MON): continue
        code = code.group(1).strip(); s = C.th_date(*dt.group(1, 2, 3)); e = C.th_date(*dt.group(4, 5, 6))
        p = progs.setdefault(code, {"id": code, "source": "eTravelWay", "url": BASE + H.unescape(title.group(1)), "title": C.txt(title.group(2)),
                                    "country": country.group(1) if country else "", "days": (e - s).days + 1, "nights": (e - s).days, "departures": []})
        n = int(seat.group(1)) if seat else 99
        p["departures"].append({"start": s.isoformat(), "end": e.isoformat(), "adult": C.num(sale.group(1)),
                                "adult_old": C.num(normal.group(1)) if normal else None, "seat": C.seat_class(n), "seats_left": n, "fire": True})
    out = list(progs.values())
    for p in out: p["max_discount"] = max([round((1 - d["adult"] / d["adult_old"]) * 100) for d in p["departures"] if d["adult_old"]] or [0])
    return out

if __name__ == "__main__":
    import json; r = fetch(); print(len(r), sum(len(p["departures"]) for p in r)); print(json.dumps(r[0], ensure_ascii=False, indent=1)[:900])
