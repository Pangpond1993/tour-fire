"""ตัวดึงข้อมูลทั่วไปจากหน้าเว็บ HTML (ใช้เมื่อผู้ใช้วางลิงก์เว็บใหม่) — อ่านเฉพาะ "การ์ดที่มีลิงก์ + ช่วงวันเดินทาง + ราคา" ที่อยู่ในหน้าจริง
หลักการ: ทุกช่วงวันที่ต้องมีราคาของตัวเองต่อท้าย ถ้าไม่มี (เช่นแสดงแค่ 'ราคาเริ่มต้น' ของทั้งการ์ด) จะไม่เดาให้ — รอบนั้นถูกข้ามและนับในรายงาน
ใช้ได้กับหน้าที่เซิร์ฟเวอร์เรนเดอร์ข้อมูลมาในหน้า (ไม่ใช่หน้าที่โหลดด้วย JavaScript) ผลลัพธ์ต้องผ่าน `tourfire.py check` / การตรวจอัตโนมัติก่อนเปิดใช้"""
import hashlib, html as H, re, urllib.parse
from datetime import date, timedelta
from . import common as C

MONTHS = {"มค": 1, "มกราคม": 1, "กพ": 2, "กุมภาพันธ์": 2, "มีค": 3, "มีนาคม": 3, "เมย": 4, "เมษายน": 4, "พค": 5, "พฤษภาคม": 5, "มิย": 6, "มิถุนายน": 6, "กค": 7, "กรกฎาคม": 7,
          "สค": 8, "สิงหาคม": 8, "กย": 9, "กันยายน": 9, "ตค": 10, "ตุลาคม": 10, "พย": 11, "พฤศจิกายน": 11, "ธค": 12, "ธันวาคม": 12}
MON = r"(?:" + "|".join(sorted({re.sub(r"(?<=.)(?=.)", r"\\.?", k) if len(k) <= 4 else k for k in MONTHS}, key=len, reverse=True)) + r")\.?"
SEP = r"\s*(?:[-–—~]|ถึง|กลับ|to)\s*"
D1 = rf"(\d{{1,2}})\s*({MON})\s*(\d{{2,4}})?"
R_THAI_X = re.compile(rf"{D1}{SEP}{D1}")                                          # 1 ธ.ค. 69 - 5 ธ.ค. 69  |  1 ธ.ค. กลับ 5 ธ.ค.
R_THAI_S = re.compile(rf"(\d{{1,2}}){SEP}(\d{{1,2}})\s*({MON})\s*(\d{{2,4}})?")   # 1-5 ธ.ค. 69
R_ISO = re.compile(r"(\d{4}-\d{2}-\d{2})" + SEP + r"(\d{4}-\d{2}-\d{2})")
R_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{2,4})" + SEP + r"(\d{1,2})/(\d{1,2})/(\d{2,4})")
R_PRICE = re.compile(r"(?:฿|THB)\s*([\d]{1,3}(?:,\d{3})+|\d{4,6})|([\d]{1,3}(?:,\d{3})+|\d{4,6})\s*(?:฿|บาท|THB)")
R_PLAIN = re.compile(r"(?<![\d,.])(\d{1,3}(?:,\d{3})+)(?![\d,])")
R_SAVE = re.compile(r"(?:ประหยัด|ลดอีก|ส่วนลด|ลด|save|discount)\s*(?:สูงสุด\s*)?$", re.I)
R_SEAT = re.compile(r"เหลือ\s*(\d+)\s*ที่")
R_DAYS = re.compile(r"(\d{1,2})\s*วัน\s*(\d{1,2})\s*คืน")
OLD_OPEN, OLD_CLOSE = "⟦", "⟧"

def _mon(tok): return MONTHS.get(re.sub(r"[.\s]", "", tok))
def _year(yy, ref):
    if yy is None: return None
    y = int(yy); y = y + 2500 if y < 100 else y
    return y - 543 if y > 2400 else y
def _mk(d, m, y, ref):
    try:
        if y: return date(y, m, d)
        return C.infer_year(d, m, ref)
    except ValueError: return None

def find_ranges(text, today=None):
    """คืนรายการ (start_iso, end_iso, pos_start, pos_end) ของช่วงวันเดินทางที่พบในข้อความ ตามลำดับ"""
    today = today or date.today(); out = []
    for m in R_ISO.finditer(text): out.append((m.group(1), m.group(2), m.start(), m.end()))
    for m in R_DMY.finditer(text):
        a = _mk(int(m.group(1)), int(m.group(2)), _year(m.group(3), today), today); b = _mk(int(m.group(4)), int(m.group(5)), _year(m.group(6), today), today)
        if a and b: out.append((a.isoformat(), b.isoformat(), m.start(), m.end()))
    for m in R_THAI_X.finditer(text):
        d1, m1, y1, d2, m2, y2 = int(m.group(1)), _mon(m.group(2)), _year(m.group(3), today), int(m.group(4)), _mon(m.group(5)), _year(m.group(6), today)
        if not (m1 and m2): continue
        a = _mk(d1, m1, y1 or _year(m.group(6), today), today)
        if not a: continue
        b = _mk(d2, m2, y2, a)
        if b and not y2 and b < a: b = _mk(d2, m2, a.year + 1, a)
        if b and not y1 and not y2 and a: pass
        if b: out.append((a.isoformat(), b.isoformat(), m.start(), m.end()))
    for m in R_THAI_S.finditer(text):
        if any(s <= m.start() < e for _, _, s, e in out): continue       # อยู่ในช่วงที่จับได้แล้ว
        d1, d2, mo, y = int(m.group(1)), int(m.group(2)), _mon(m.group(3)), _year(m.group(4), today)
        if not mo or d1 > 31 or d2 > 31: continue
        b = _mk(d2, mo, y, today)
        if not b: continue
        a = _mk(d1, mo, b.year, b) if d1 <= d2 else _mk(d1, (mo - 2) % 12 + 1, b.year - (1 if mo == 1 else 0), b)
        if a: out.append((a.isoformat(), b.isoformat(), m.start(), m.end()))
    out.sort(key=lambda x: x[2]); res, last = [], -1
    for r in out:
        if r[2] >= last: res.append(r); last = r[3]
    return res

def prices_in(seg, plain=False):
    """คืน [(ค่า, เป็นราคาเดิม?)] เรียงตามที่ปรากฏ ข้ามตัวเลขที่เป็น 'ประหยัด/ลด ...' และเหรียญสะสม  plain=True: รับตัวเลขคอมมาที่ไม่มีสัญลักษณ์เงินด้วย (ใช้เมื่อทั้งบล็อกไม่มี ฿/บาท)"""
    out = []
    for m in (R_PLAIN if plain else R_PRICE).finditer(seg):
        v = int((m.group(1) if plain else (m.group(1) or m.group(2))).replace(",", "")); pre = seg[max(0, m.start() - 14):m.start()]
        if R_SAVE.search(pre.strip()) or v < 1000: continue
        out.append((v, OLD_OPEN in seg[max(0, m.start() - 4):m.start()] or OLD_OPEN in pre[-6:]))
    return out

def to_text(block_html):
    h = re.sub(r"<(script|style)\b.*?</\1>", " ", block_html, flags=re.S | re.I)
    h = re.sub(r"<(s|del|strike)\b[^>]*>(.*?)</\1>", lambda m: f" {OLD_OPEN}" + re.sub(r"<[^>]+>", " ", m.group(2)) + f"{OLD_CLOSE} ", h, flags=re.S | re.I)
    h = re.sub(r"<([a-z0-9]+)\b[^>]*class=\"[^\"]*(?:strike|line-through|old-?price|price-old|oldPrice|normal)[^\"]*\"[^>]*>(.*?)</\1>", lambda m: f" {OLD_OPEN}" + re.sub(r"<[^>]+>", " ", m.group(2)) + f"{OLD_CLOSE} ", h, flags=re.S | re.I)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<!--.*?-->", "", h, flags=re.S)))).strip()

TRACK = re.compile(r"^(utm_|fbclid|gclid|ref$|ref_|session|sid$|_ga|mc_)", re.I)
def _canon(u):
    """ลิงก์ที่ใช้ระบุโปรแกรม: ตัด #fragment และพารามิเตอร์ติดตาม แต่เก็บพารามิเตอร์อื่น (บางเว็บใส่รหัสโปรแกรมใน ?file=…/?id=…)"""
    p = urllib.parse.urlsplit(u.split("#")[0]); q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True) if not TRACK.match(k) and k.lower() not in ("book", "page", "sort")]
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(q), ""))

def split_blocks(page):
    """เลือกวิธีแยกบล็อกที่ได้จำนวนรอบเดินทางมากกว่า: container ตาม class หรือแยกตามลิงก์ซ้ำ ๆ"""
    a, b = _split_class(page), _split_anchor(page)
    score = lambda bl: sum(len(find_ranges(to_text(x))) for x in bl)
    return a if score(a) >= score(b) else b

def _split_class(page):
    """แยกหน้าเป็นบล็อกการ์ด: 1) container ที่ class บอกว่าเป็นการ์ด/รายการ  2) ถ้าไม่พบ แยกตามลิงก์ซ้ำ ๆ"""
    cands = []
    for m in re.finditer(r"<(article|li|div|section|tr)\b[^>]*class=\"[^\"]*(?:card|item|tour|package|product|result|deal|program|round)[^\"]*\"[^>]*>", page, re.I):
        tag, start, depth, i = m.group(1).lower(), m.start(), 0, m.start()
        for t in re.finditer(rf"<(/?){tag}\b", page[start:start + 60000], re.I):
            depth += -1 if t.group(1) else 1
            if depth == 0: cands.append((start, start + t.end() + 1)); break
    blocks = []
    for s, e in cands:
        seg = page[s:e]
        if "<a " not in seg or not (R_PRICE.search(seg) or R_PLAIN.search(seg)) or not find_ranges(to_text(seg)): continue
        if any(s2 >= s and e2 <= e and (s2, e2) != (s, e) and "<a " in page[s2:e2] and find_ranges(to_text(page[s2:e2])) and (R_PRICE.search(page[s2:e2]) or R_PLAIN.search(page[s2:e2])) for s2, e2 in cands): continue   # มีบล็อกที่เล็กกว่าที่ครบเงื่อนไขอยู่ข้างใน → ใช้อันเล็ก
        blocks.append(seg)
    return blocks

def _split_anchor(page):
    anchors = [m for m in re.finditer(r"<a\b[^>]*href=\"([^\"#][^\"]*)\"", page, re.I)]
    cut = [m.start() for m in anchors]; out = []
    for i, st in enumerate(cut):
        en = cut[i + 1] if i + 1 < len(cut) else min(len(page), st + 4000); seg = page[st:min(en, st + 4000)]
        if (R_PRICE.search(seg) or R_PLAIN.search(seg)) and find_ranges(to_text(seg)): out.append(seg)
    return out

def parse_block(seg, base, today=None):
    link, title = None, ""
    for m in re.finditer(r"<a\b[^>]*href=\"([^\"#][^\"]*)\"[^>]*>(.*?)</a>", seg, re.S | re.I):
        href = urllib.parse.urljoin(base, H.unescape(m.group(1))); t = C.txt(m.group(2))
        if href.startswith("http") and not re.search(r"(facebook|line\.me|tel:|mailto:|instagram|youtube|tiktok)", href, re.I):
            if link is None: link = href
            if len(t) > len(title): title, link = t, href
    hm = re.search(r"<h[1-4][^>]*>(.*?)</h[1-4]>", seg, re.S | re.I)
    if hm and len(C.txt(hm.group(1))) >= 6: title = C.txt(hm.group(1))
    if not title: tm = re.search(r'(?:title|aria-label|alt)="([^"]{8,})"', seg); title = H.unescape(tm.group(1)) if tm else ""
    text = to_text(seg); rngs = find_ranges(text, today); deps, skipped = [], 0
    plain = not R_PRICE.search(text); prices_in_ = lambda t: prices_in(t, plain)
    after = sum(1 for i, r in enumerate(rngs) if prices_in_(text[r[3]:(rngs[i + 1][2] if i + 1 < len(rngs) else len(text))]))
    before = sum(1 for i, r in enumerate(rngs) if prices_in_(text[(rngs[i - 1][3] if i else 0):r[2]]))
    prior_mode = bool(rngs) and after == 0 and before >= max(1, len(rngs) // 2)      # บางเว็บวางราคา "ก่อน" ช่วงวันที่ — ใช้เมื่อทั้งบล็อกเป็นรูปแบบนั้นเท่านั้น
    for i, (a, b, ps, pe) in enumerate(rngs):
        nxt = rngs[i + 1][2] if i + 1 < len(rngs) else len(text); pr = prices_in_(text[pe:nxt])
        if not pr and prior_mode: pr = prices_in_(text[(rngs[i - 1][3] if i else 0):ps])[-2:]
        if not pr: skipped += 1; continue
        olds = [v for v, o in pr if o]; news = [v for v, o in pr if not o]
        if olds and news: old, now = max(olds), news[0]
        elif len(news) >= 2 and news[0] > news[1]: old, now = news[0], news[1]
        else: old, now = None, (news[0] if news else olds[0])
        seg_txt = text[pe:nxt]; sm = R_SEAT.search(seg_txt)
        sl = int(sm.group(1)) if sm else (0 if re.search(r"เต็ม|sold\s*out", seg_txt, re.I) else None)
        deps.append({"start": a, "end": b, "adult": now, "adult_old": old if old and old > now else None, "seat": C.seat_class(sl) if sl is not None else "available", "seats_left": sl if sl else (0 if sl == 0 else None),
                     "fire": bool(re.search(r"ไฟไหม้|flash", seg_txt, re.I))})
    if len(rngs) > 1 and skipped and len(deps) == 1:        # หลายช่วงวันที่แต่มีราคาเดียวต่อท้าย = ราคาเริ่มต้นของทั้งการ์ด ไม่ใช่ราคาของรอบสุดท้าย → ไม่เดา ทิ้งทั้งบล็อก
        skipped += len(deps); deps = []
    dm = R_DAYS.search(text)
    return {"url": link, "title": title, "text": text, "days": int(dm.group(1)) if dm else None, "nights": int(dm.group(2)) if dm else None, "departures": deps, "skipped_dates": skipped}

class AutoHtml:
    def __init__(self, cfg):
        self.cfg = cfg; self.META = {"id": cfg["id"], "name": cfg.get("name") or cfg["id"], "site": cfg.get("site") or cfg["url"], "kind": "auto_html",
                                     "coverage": cfg.get("coverage") or "อ่านอัตโนมัติจากหน้ารายการ (ตัวอ่านทั่วไป) — เฉพาะการ์ดที่มีช่วงวันเดินทางและราคาของรอบนั้น"}
    def pages(self):
        base = self.cfg["url"]; urls = [base] + list(self.cfg.get("pages", [])); seen = set(); first = None
        for u in urls[: self.cfg.get("max_pages", 5)]:
            if u in seen: continue
            seen.add(u); h = C.get(u, ttl=self.cfg.get("ttl", C.LIST_TTL), tag="auto_" + self.cfg["id"], guard=bool(self.cfg.get("user_supplied"))); first = first or h; yield u, h
        n, pn = 2, self.cfg.get("page_param")
        while pn and n <= self.cfg.get("max_pages", 5):                       # เลื่อนหน้าอัตโนมัติด้วย ?page=N (ถ้าตั้ง page_param)
            sep = "&" if "?" in base else "?"; u = f"{base}{sep}{pn}={n}"; h = C.get(u, ttl=self.cfg.get("ttl", C.LIST_TTL), tag="auto_" + self.cfg["id"], guard=bool(self.cfg.get("user_supplied")))
            if not h: break
            yield u, h; n += 1
    def fetch(self):
        cfg = self.cfg
        if cfg["url"].startswith("http") and not cfg.get("ignore_robots") and C.robots_allowed(cfg["url"]) is False: raise RuntimeError("robots.txt ของเว็บนี้ห้ามเก็บหน้านี้")
        progs, any_page = {}, False; self.stats = {"blocks": 0, "skipped_dates": 0, "departures": 0}
        for u, h in self.pages():
            if not h: continue
            any_page = True
            for seg in split_blocks(h):
                b = parse_block(seg, u); self.stats["blocks"] += 1; self.stats["skipped_dates"] += b["skipped_dates"]; self.stats["departures"] += len(b["departures"])
                if not b["url"] or not b["departures"]: continue
                key = _canon(b["url"]); pid = cfg.get("id_from_url_regex") and (re.search(cfg["id_from_url_regex"], key) or [None, None])[1] or hashlib.md5(key.encode()).hexdigest()[:10]
                p = progs.setdefault(key, {"id": pid, "source": self.META["name"], "url": b["url"], "title": b["title"], "country_th": "", "days": b["days"], "nights": b["nights"], "airline": None, "direct": False, "no_shop": "ไม่ลงร้าน" in b["text"] or "ไม่เข้าร้าน" in b["text"],
                                          "highlights": "", "departures": [], "_text": b["text"][:400]})
                for d in b["departures"]:
                    if not any(x["start"] == d["start"] and x["adult"] == d["adult"] for x in p["departures"]): p["departures"].append(d)
        if not any_page: raise RuntimeError("ดึงหน้าไม่ได้ (ว่าง/ผิดพลาด)")
        out = []
        for p in progs.values():
            try: import pipeline; p["country_th"] = pipeline.canon_country("", p["title"] + " " + p.pop("_text")) 
            except Exception: p.pop("_text", None)
            if p["country_th"] in ("อื่น ๆ", "ไม่ระบุ"): p["country_th"] = ""
            p["max_discount"] = max([round((1 - d["adult"] / d["adult_old"]) * 100) for d in p["departures"] if d["adult_old"]] or [0]); out.append(p)
        return out

def make(cfg): return AutoHtml(cfg)
