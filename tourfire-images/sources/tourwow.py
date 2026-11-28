"""Tourwow (tourwow.com) — robots.txt: Allow / (ห้ามเฉพาะ query filter) ; ดึง /fire-sale-tour + หน้ารายละเอียดทุกโปรแกรม"""
import os, html as H, re, time, hashlib, pathlib, urllib.request, concurrent.futures as cf
from datetime import date, timedelta

META = {"id": "tourwow", "name": "Tourwow", "site": "https://tourwow.com", "kind": "scraper",
        "coverage": "หน้า “ทัวร์ไฟไหม้” รวมและรายประเทศ + หน้ารายละเอียด (รอบ ราคาเดิม สถานะที่นั่ง) · สถานะที่นั่งเป็นระดับ ไม่ใช่จำนวน"}

BASE = "https://tourwow.com"
LIST_TTL = int(os.environ.get("FIRE_LIST_TTL", 600))      # หน้ารายการ: รีเฟรชทุก 10 นาที
DETAIL_TTL = int(os.environ.get("FIRE_DETAIL_TTL", 7200))  # หน้ารายละเอียด: ทุก 2 ชม.
UA = "FireTourAggregator/0.1 (research prototype)"
CACHE = pathlib.Path(__file__).resolve().parent.parent / "cache"
TH_MON = {"ม.ค.":1,"ก.พ.":2,"มี.ค.":3,"เม.ย.":4,"พ.ค.":5,"มิ.ย.":6,"ก.ค.":7,"ส.ค.":8,"ก.ย.":9,"ต.ค.":10,"พ.ย.":11,"ธ.ค.":12}
SEAT = {"ที่นั่งว่าง": "available", "เหลือน้อย": "low", "ใกล้เต็ม": "almost_full", "เต็มแล้ว": "full"}

def get(path, ttl=3600):
    f = CACHE / ("tw_" + hashlib.md5(path.encode()).hexdigest() + ".html")
    if f.exists() and time.time() - f.stat().st_mtime < ttl: return f.read_text("utf-8")
    time.sleep(0.6)
    req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
    for i in range(2):
        try:
            t = urllib.request.urlopen(req, timeout=25).read().decode("utf-8"); f.write_text(t, "utf-8"); return t
        except Exception: time.sleep(2 * (i + 1))
    return ""

def piped(h):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    t = re.sub(r"<[^>]+>", "|", t); t = H.unescape(t)
    return re.sub(r"\|(\s*\|)*", "|", t)

def num(s): return int(s.replace(",", ""))
def infer(day, mon, ref):  # เดาปีของวันที่ที่ไม่มีปี: เลือกปีที่ใกล้ ref ที่สุดโดยไม่เกินล่วงหน้า ~ 14 เดือน
    for y in (ref.year, ref.year + 1):
        d = date(y, mon, day)
        if d >= ref - timedelta(days=5): return d
    return date(ref.year + 1, mon, day)

def parse_detail(h, today):
    d = {}
    bc = re.findall(r'"name":"([^"]+)","item":"https://tourwow.com/[^"]*"', h)
    if len(bc) >= 3: d["country_th"] = bc[1]; d["destination"] = bc[2]
    if len(bc) >= 4: d["title"] = H.unescape(bc[3])
    mm = re.search(r'"description":"([^"]*)"', h)
    if mm:
        n = re.search(r"(\d+) วัน (\d+) คืน", mm.group(1))
        if n: d["days"], d["nights"] = int(n.group(1)), int(n.group(2))
    p = piped(h)
    mm = re.search(r"บิน(?:ตรง)?([^|·]*?)\s*จาก[^|·]+·\s*([^|]+)", p)
    if mm: d["airline"] = mm.group(1).strip().replace("ตรง", ""); d["hotel_note"] = mm.group(2).strip()[:100]
    d["direct"] = "บินตรง" in p
    mm = re.search(r"1\. ไฮไลท์เส้นทาง & แลนด์มาร์กสำคัญ\|([^|]+)", p); d["highlights"] = mm.group(1)[:220] if mm else ""
    mm = re.search(r"3\. สิทธิพิเศษ[^|]*\|([^|]+)", p); d["perks"] = mm.group(1)[:140] if mm else ""
    d["no_shop"] = "ไม่ลงร้าน" in p
    i = p.find("|วันที่|ราคา|ที่นั่ง|"); deps = []
    pat = re.compile(r"\|\S{1,3} (\d{1,2})(?: (\S+?))?–(\d{1,2}) (\S+?)\|(?:([\d,]+)\|)?([\d,]+)\.-\|\S\|(ที่นั่งว่าง|เหลือน้อย|ใกล้เต็ม|เต็มแล้ว)\|")
    for m in pat.finditer(p[i:] if i >= 0 else ""):
        d1, m1, d2, m2, old, price, seat = m.groups()
        m1 = m1 or m2
        if m1 not in TH_MON or m2 not in TH_MON: continue
        s = infer(int(d1), TH_MON[m1], today)
        e = date(s.year + (1 if TH_MON[m2] < s.month else 0), TH_MON[m2], int(d2))
        deps.append({"start": s.isoformat(), "end": e.isoformat(), "adult": num(price), "adult_old": num(old) if old else None, "seat": SEAT[seat]})
    d["departures"] = deps
    try: from . import common as _C; d["image"] = _C.og_image(h)
    except Exception: d["image"] = None
    return d

def fetch(details=True):
    today = date.today()
    slugs = sorted(set(re.findall(r'href="/([a-z-]+-tour)"', get("/", ttl=DETAIL_TTL))) - {"fire-sale-tour", "holiday-tour"})
    pages = ["/fire-sale-tour"] + [f"/{x}/fire-sale" for x in slugs]
    seen, items, fire = set(), [], {}
    with cf.ThreadPoolExecutor(4) as ex: htmls = list(ex.map(lambda u: get(u, ttl=LIST_TTL), pages))
    for h in htmls:
        if "ทัวร์ไฟไหม้" not in h: continue
        for u, name in re.findall(r'"url":"https://tourwow.com(/tours/[^"]+)","name":"([^"]+)"', h):
            if u not in seen: seen.add(u); items.append({"path": u, "url": BASE + u, "title": name, "id": u.rsplit("/", 1)[-1]})
        for u in dict.fromkeys(re.findall(r'href="(/tours/tw\d+)"', h)):
            if u not in seen: seen.add(u); items.append({"path": u, "url": BASE + u, "id": u.rsplit("/", 1)[-1]})
        # การ์ดบนหน้าไฟไหม้ -> รอบที่ถูกจัดเป็นไฟไหม้จริงตามนิยามของ Tourwow (ลด>=20% และออกเดินทางใน 30 วัน)
        for m in re.finditer(r'<a [^>]*href="(/tours/tw\d+)"[^>]*aria-label="[^"]*"><span[^>]*>ลด (\d+)%</span></a><div[^>]*><b>\S+ (\d+) ([^<]+)</b>', h):
            mon = m.group(4).strip()
            if mon in TH_MON: fire.setdefault(m.group(1), set()).add(infer(int(m.group(3)), TH_MON[mon], today).isoformat())
    def one(it):
        det = parse_detail(get(it["path"], ttl=DETAIL_TTL), today) if details else {}
        return det
    with cf.ThreadPoolExecutor(4) as ex:
        for it, det in zip(items, ex.map(one, items)):
            it.update({k: v for k, v in det.items() if v not in (None, "", [])})
            for dep in it.get("departures", []):
                dep["fire"] = dep["start"] in fire.get(it["path"], set())
            it["source"] = "Tourwow"; it["source_url"] = it["url"]
    return [i for i in items if i.get("departures")]

if __name__ == "__main__":
    import json
    r = fetch(); print(len(r)); print(json.dumps(r[0], ensure_ascii=False, indent=1)[:2500])
    print(sum(1 for i in r for d in i["departures"] if d["fire"]), "fire departures")
