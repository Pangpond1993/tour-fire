"""Tourkrub (tourkrub.co) — robots.txt: Allow /  ; ดึงหน้า "ทัวร์ไฟไหม้" + หน้ารายละเอียดทุกแพ็คเกจ
เก็บ HTML ไว้ใน cache/ เพื่อไม่ยิงซ้ำ และหน่วงเวลาระหว่างคำขอ"""
import os, html as H, re, time, hashlib, pathlib, urllib.request, concurrent.futures as cf
from datetime import date

META = {"id": "tourkrub", "name": "Tourkrub", "site": "https://tourkrub.co", "kind": "scraper",
        "coverage": "หน้า “ทัวร์ไฟไหม้” ทุกหน้า + หน้ารายละเอียดทุกโปรแกรม (ตารางรอบ ราคาเดิม/ใหม่ ราคาเด็ก) · ไม่มีจำนวนที่นั่ง"}

BASE = "https://tourkrub.co"
LIST_TTL = int(os.environ.get("FIRE_LIST_TTL", 600))      # หน้ารายการ: รีเฟรชทุก 10 นาที
DETAIL_TTL = int(os.environ.get("FIRE_DETAIL_TTL", 7200))  # หน้ารายละเอียด: ทุก 2 ชม.
UA = "FireTourAggregator/0.1 (research prototype)"
CACHE = pathlib.Path(__file__).resolve().parent.parent / "cache"
TH_MON = {"ม.ค.":1,"ก.พ.":2,"มี.ค.":3,"เม.ย.":4,"พ.ค.":5,"มิ.ย.":6,"ก.ค.":7,"ส.ค.":8,"ก.ย.":9,"ต.ค.":10,"พ.ย.":11,"ธ.ค.":12}

def get(path, ttl=3600):
    f = CACHE / (hashlib.md5(path.encode()).hexdigest() + ".html")
    if f.exists() and time.time() - f.stat().st_mtime < ttl: return f.read_text("utf-8")
    time.sleep(0.6)
    req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
    for i in range(2):
        try:
            t = urllib.request.urlopen(req, timeout=25).read().decode("utf-8"); f.write_text(t, "utf-8"); return t
        except Exception: time.sleep(2 * (i + 1))
    return ""

def txt(s): return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<!--.*?-->", "", s)))).strip()
def num(s): return int(s.replace(",", ""))

def parse_listing(h):
    out = []
    for c in h.split("package-card_card___BWfO")[1:]:
        m = re.search(r'href="(/tours/(\d+)-[^"]+)"', c)
        if not m: continue
        t = txt(c)
        d = {"id": m.group(2), "path": m.group(1), "url": BASE + m.group(1)}
        mm = re.search(r"ลดสูงสุด (\d+) ?%", t); d["max_discount"] = int(mm.group(1)) if mm else 0
        mm = re.search(r"ลดสูงสุด \d+ ?% (.+?) ทัวร์ \S+ \d+ วัน", t)
        if mm: d["dest_list"] = mm.group(1)
        mm = re.search(r"ทัวร์ (\S+) (\d+) วัน (\d+) คืน", t)
        if mm: d["country"], d["days"], d["nights"] = mm.group(1), int(mm.group(2)), int(mm.group(3))
        pr = re.findall(r"([\d,]{4,}) เริ่มต้น ([\d,]{4,})", t)
        if pr: d["price_old"], d["price"] = num(pr[-1][0]), num(pr[-1][1])
        out.append(d)
    return out

def parse_detail(h):
    d = {}
    mm = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S); d["title"] = txt(mm.group(1)) if mm else ""
    bc = re.findall(r'"name":"([^"]+)","item":"https://tourkrub.co/[^"]*"', h)
    if len(bc) >= 2: d["country_th"] = bc[1]
    mm = re.search(r"BT-[A-Z0-9_-]+", d["title"]); d["code"] = mm.group(0) if mm else None
    mm = re.search(r"(\d+)\s*วัน\s*(\d+)\s*คืน", d["title"] + " " + txt(h)[:600])
    if mm: d["days"], d["nights"] = int(mm.group(1)), int(mm.group(2))
    t = txt(h)
    mm = re.search(r"ไฮไลท์ทัวร์ (.*?) สไตล์การเที่ยว", t); d["highlights"] = mm.group(1)[:200] if mm else ""
    mm = re.search(r"บินตรง", t); d["direct"] = bool(mm)
    mm = re.search(r"ไม่เข้าร้านรัฐบาล", t); d["no_shop"] = bool(mm)
    # ตารางวันเดินทาง
    deps = []
    for row in re.findall(r"<tr>(.*?)</tr>", h, re.S):
        dates = re.findall(r"<span[^>]*>\s*([^<]*?\d{1,2} \S+ \d{2})\s*</span>", row)
        if len(dates) < 2: continue
        tds = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(tds) < 2: continue
        def prices(td):
            nums = [num(x) for x in re.findall(r"(?<![\d,])(\d{1,3}(?:,\d{3})+)(?![\d,])", re.sub(r"<[^>]+>", " ", td))]
            fire = "fire-icon" in td
            if not nums: return None, None, False
            return (nums[0] if len(nums) > 1 else None), nums[-1], fire
        old, now, fire = prices(tds[1]); cold, cnow, _ = prices(tds[2]) if len(tds) > 2 else (None, None, False)
        def pd(s):
            m = re.search(r"(\d{1,2}) (\S+) (\d{2})$", s.strip())
            return date(2000 + int(m.group(3)), TH_MON[m.group(2)], int(m.group(1))).isoformat() if m and m.group(2) in TH_MON else None
        hol = re.search(r"วันหยุด (\d+) วัน", txt(tds[0]))
        deps.append({"start": pd(dates[0]), "end": pd(dates[1]), "adult_old": old, "adult": now, "fire": fire,
                     "child": cnow, "holiday_days": int(hol.group(1)) if hol else 0})
    d["departures"] = [x for x in deps if x["start"] and x["adult"]]
    mm = re.search(r"โรงแรมและที่พัก ระดับ (.*?) (?:ช่วงเดินทาง|ค่าทัวร์รวม)", t)
    hot = re.findall(r"(?:^| )\d+ ((?:พัก|[A-Za-z]).*?เทียบเท่า)", mm.group(1)) if mm else []
    d["hotels"] = list(dict.fromkeys(x.strip()[:80] for x in hot))[:8]
    mm = re.search(r"(?:ทัวร์ \S+ \d+ วัน \d+ คืน.*?)(Thai \S+|การบินไทย|[A-Z][A-Za-z ]+Airlines?|[A-Z][A-Za-z ]+Air\b)", d["title"])
    d["airline"] = mm.group(1) if mm else None
    try: from . import common as _C; d["image"] = _C.og_image(h)
    except Exception: d["image"] = None
    return d

def fetch(max_pages=40, details=True):
    items, seen = [], set()
    for p in range(1, max_pages + 1):
        cards = parse_listing(get("/last-minute-deals" + (f"?page={p}" if p > 1 else ""), ttl=LIST_TTL))
        new = [c for c in cards if c["id"] not in seen]
        if not new: break
        for c in new: seen.add(c["id"]); items.append(c)
    if details:
        with cf.ThreadPoolExecutor(4) as ex:
            for it, det in zip(items, ex.map(lambda i: parse_detail(get(i["path"], ttl=DETAIL_TTL)), items)):
                it.update({k: v for k, v in det.items() if v not in (None, "", [])})
    for it in items: it["source"] = "Tourkrub"; it["source_url"] = it["url"]
    return items

if __name__ == "__main__":
    import json, sys
    r = fetch(max_pages=int(sys.argv[1]) if len(sys.argv) > 1 else 1, details=len(sys.argv) > 2)
    print(len(r)); print(json.dumps(r[:2], ensure_ascii=False, indent=1))
