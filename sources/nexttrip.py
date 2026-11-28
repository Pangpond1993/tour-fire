"""Next Trip Holiday — /promotions (+ ตามประเทศ) เพื่อหาโปรแกรม แล้วเปิดหน้ารายละเอียดทุกโปรแกรมเพื่ออ่านตารางรอบเดินทาง/ราคา/ที่นั่ง"""
import re, concurrent.futures as cf
from . import common as C

META = {"id": "nexttrip", "name": "Next Trip", "site": "https://www.nexttripholiday.com", "kind": "scraper",
        "coverage": "เฉพาะโปรแกรมที่อยู่ในหน้าโปรโมชั่น (รวมรายประเทศบางหน้า) + หน้ารายละเอียด · มีจำนวนที่นั่ง"}

BASE = "https://www.nexttripholiday.com"
PAGES = ["/promotions", "/promotions/china", "/promotions/europe", "/promotions/japan"]
SLUG = {"china": "จีน", "japan": "ญี่ปุ่น", "korea": "เกาหลี", "vietnam": "เวียดนาม", "taiwan": "ไต้หวัน", "hongkong": "ฮ่องกง", "hong-kong": "ฮ่องกง", "europe": "ยุโรป",
        "singapore": "สิงคโปร์", "switzerland": "สวิตเซอร์แลนด์", "italy": "อิตาลี", "turkey": "ตุรกี", "india": "อินเดีย", "russia": "รัสเซีย", "georgia": "จอร์เจีย", "indonesia": "อินโดนีเซีย"}

def detail(h, path):
    p = C.piped(h); d = {}
    m = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S); d["title"] = C.txt(m.group(1)) if m else ""
    m = re.search(r"รหัสทัวร์\|(NT\d+)", p); d["code"] = m.group(1) if m else None
    m = re.search(r"ระยะเวลา\|(\d+) วัน (\d+) คืน", p)
    if m: d["days"], d["nights"] = int(m.group(1)), int(m.group(2))
    m = re.search(r"สายการบิน\|([^|]+)", p); d["airline"] = m.group(1).strip() if m else None
    m = re.search(r"ที่พัก\|(\d) ดาว", p); d["hotel_note"] = f"โรงแรม {m.group(1)} ดาว" if m else None
    m = re.search(r"เมืองที่ไป\|([^|]+)", p); d["highlights"] = m.group(1).strip() if m else ""
    d["no_shop"] = "ไม่ลงร้าน" in d["title"]; d["direct"] = "บินตรง" in p
    m = re.search(r"ราคาปกติ ?\|?฿([\d,]+)", p); normal = C.num(m.group(1)) if m else None
    i = p.find("ตาราง|ปฏิทิน|"); seg = p[i:] if i >= 0 else p
    deps = []
    pat = re.compile(r"(\d{1,2})(?: (\S+?))?–(\d{1,2}) (\S+) (\d{2})\|(เต็ม|เหลือ (\d+) ที่[^|]*|[^|]{0,24})\|(?:[^|฿]*\|){0,3}?฿([\d,]+)")
    for m in pat.finditer(seg):
        d1, m1, d2, m2, yy, st, n, price = m.groups(); m1 = m1 or m2
        if m1 not in C.TH_MON or m2 not in C.TH_MON: continue
        try:
            e = C.th_date(d2, m2, yy)
            if m1 == m2 and int(d1) > int(d2):          # ข้ามเดือน เช่น 29–2 ม.ค. -> เริ่มเดือนก่อนหน้า
                pm = e.month - 1 or 12; s = e.replace(year=e.year - (1 if pm == 12 else 0), month=pm, day=int(d1))
            else: s = C.th_date(d1, m1, yy)
        except ValueError: continue
        now = C.num(price); left = int(n) if n else (0 if st == "เต็ม" else 99)
        deps.append({"start": s.isoformat(), "end": e.isoformat(), "adult": now, "adult_old": normal if normal and normal > now else None,
                     "seat": C.seat_class(left), "seats_left": left, "fire": bool(normal and normal > now)})
    d["departures"] = deps; d["image"] = C.og_image(h)
    return d

def fetch():
    paths = []
    for pg in PAGES:
        for u in re.findall(r'href="(/tour/[^"?]+)', C.get(BASE + pg, ttl=C.LIST_TTL, tag="nexttrip")):
            if u not in paths: paths.append(u)
    def one(u):
        try: return u, detail(C.get(BASE + u, ttl=C.DETAIL_TTL, tag="nexttrip"), u)
        except Exception: return u, {"departures": []}
    out = []
    with cf.ThreadPoolExecutor(4) as ex:
        for u, d in ex.map(one, paths):
            if not d["departures"]: continue
            seg = u.split("/")
            d.update(id=seg[-1], source="Next Trip", url=BASE + u, country=SLUG.get(seg[2], seg[2]) if len(seg) > 2 else "")
            d["max_discount"] = max([round((1 - x["adult"] / x["adult_old"]) * 100) for x in d["departures"] if x["adult_old"]] or [0])
            out.append({k: v for k, v in d.items() if v not in (None, "")})
    return out

if __name__ == "__main__":
    import json; r = fetch(); print(len(r), sum(len(p["departures"]) for p in r)); print(json.dumps(r[0], ensure_ascii=False, indent=1)[:1500])
