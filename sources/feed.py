"""แหล่งข้อมูลแบบ "ตั้งค่าเอา" — เพิ่มแหล่งจาก CSV / JSON / Google Sheet (publish เป็น CSV) โดยไม่ต้องเขียนโค้ด
ตั้งค่าใน sources.json → "feeds": [ {...} ]  ดูตัวอย่างและความหมายทุกฟิลด์ใน docs/ADD-A-SOURCE.md
รองรับ 2 รูปแบบข้อมูล:  flat = 1 แถวต่อ 1 รอบเดินทาง (จัดกลุ่มเป็นโปรแกรมด้วยคอลัมน์ id)  |  nested (JSON) = โปรแกรมมีรายการ departures ซ้อนอยู่"""
import csv, io, json, re
from datetime import date, datetime
from . import common as C

TRUE = {"true", "yes", "y", "1", "ใช่", "มี", "บินตรง", "ไม่ลงร้าน"}
FALSE = {"false", "no", "n", "0", "ไม่", "ไม่ใช่", "ไม่มี", ""}
SEAT_DEFAULT = {"full": "full", "เต็ม": "full", "sold out": "full", "soldout": "full", "available": "available", "ว่าง": "available", "ที่นั่งว่าง": "available", "low": "low", "เหลือน้อย": "low", "almost_full": "almost_full", "ใกล้เต็ม": "almost_full"}

def _get(rec, path):
    """อ่านค่าจากชื่อคอลัมน์ หรือ path แบบ a.b.c สำหรับ JSON"""
    if path is None: return None
    if isinstance(rec, dict) and path in rec: return rec[path]
    cur = rec
    for part in str(path).split("."):
        if isinstance(cur, dict) and part in cur: cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur): cur = cur[int(part)]
        else: return None
    return cur

def to_int(v):
    if v is None: return None
    if isinstance(v, bool): return None
    if isinstance(v, (int, float)): return int(round(v))
    s = re.sub(r"[^\d.\-]", "", str(v));  return int(round(float(s))) if re.fullmatch(r"-?\d+(\.\d+)?", s or "x") else None
def to_bool(v):
    if isinstance(v, bool): return v
    return str(v).strip().lower() in TRUE if v is not None else False
def to_date(v, fmt="auto"):
    """คืน YYYY-MM-DD หรือ None   fmt: auto (ISO, d/m/Y, พ.ศ.→ค.ศ.) | strptime pattern เช่น %d/%m/%Y"""
    if v is None or str(v).strip() == "": return None
    s = str(v).strip()[:32]
    try:
        if fmt not in ("auto", "iso"): d = datetime.strptime(s, fmt).date()
        else:
            m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)
            if m: d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            else:
                m = re.match(r"^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})", s)
                if not m: return None
                dd, mm, yy = int(m.group(1)), int(m.group(2)), int(m.group(3)); yy = yy + 2000 if yy < 100 else yy; d = date(yy, mm, dd)
        if d.year > 2400: d = d.replace(year=d.year - 543)          # พ.ศ. → ค.ศ.
        return d.isoformat()
    except Exception: return None

class Feed:
    def __init__(self, cfg):
        self.cfg = cfg; self.META = {"id": cfg["id"], "name": cfg.get("name") or cfg["id"], "site": cfg.get("site") or cfg.get("url", ""), "kind": "feed:" + cfg.get("kind", "csv"),
                                     "coverage": cfg.get("coverage") or "ข้อมูลจากฟีดที่ตั้งค่าไว้ (CSV/JSON)"}
    def _load(self):
        url = self.cfg["url"]
        if not self.cfg.get("ignore_robots") and url.startswith("http") and C.robots_allowed(url) is False:
            raise RuntimeError("robots.txt ของเว็บนี้ห้ามเก็บ URL นี้ (ถ้าเป็นข้อมูลของคุณเองให้ตั้ง ignore_robots=true)")
        txt = C.get(url, ttl=self.cfg.get("ttl", C.LIST_TTL), tag="feed_" + self.cfg["id"], guard=bool(self.cfg.get("user_supplied")))
        if not txt: raise RuntimeError("ดึงฟีดไม่ได้ (ว่าง/ผิดพลาด)")
        if self.cfg.get("kind", "csv") == "json":
            data = json.loads(txt); path = self.cfg.get("records_path")
            return _get(data, path) if path else data
        return list(csv.DictReader(io.StringIO(txt.lstrip("﻿"))))
    def fetch(self):
        cfg, F, recs = self.cfg, self.cfg.get("fields", {}), self._load()
        if not isinstance(recs, list): raise RuntimeError("records_path ไม่ชี้ไปที่รายการ (list)")
        fmt = cfg.get("date_format", "auto"); smap = {**SEAT_DEFAULT, **{k.lower(): v for k, v in (cfg.get("seat_status_map") or {}).items()}}; mult = cfg.get("price_multiplier", 1)
        progs, order = {}, []
        def prog_from(rec, key):
            g = lambda f: _get(rec, F.get(f)) if F.get(f) else None
            pid = str(g("id") if g("id") not in (None, "") else key).strip()
            return {"id": pid, "source": self.META["name"], "url": str(g("url") or cfg.get("url_template", "").replace("{id}", pid) or cfg.get("url_fallback") or ""), "title": str(g("title") or "").strip(), "code": g("code"),
                    "country_th": str(g("country") or "").strip(), "destination": g("destination"), "days": to_int(g("days")), "nights": to_int(g("nights")), "airline": g("airline") or None,
                    "direct": to_bool(g("direct")), "no_shop": to_bool(g("no_shop")), "highlights": str(g("highlights") or ""), "hotels": [h.strip() for h in str(g("hotels") or "").split("|") if h.strip()], "departures": []}
        def dep_from(rec, D):
            g = lambda f: _get(rec, D.get(f)) if D.get(f) else None
            price = to_int(g("price")); old = to_int(g("price_old")); s = to_date(g("start"), fmt); e = to_date(g("end"), fmt)
            if price is not None: price = int(price * mult); old = int(old * mult) if old is not None else None
            if e is None and s and cfg.get("derive_end_from_days"): pass
            sl = to_int(g("seats")); st = str(g("status") or "").strip().lower()
            seat = smap.get(st) or (C.seat_class(sl) if sl is not None else "available")
            return {"start": s, "end": e, "adult": price, "adult_old": old if old and price and old > price else None, "seat": seat, "seats_left": sl, "fire": to_bool(g("fire")), "child": to_int(g("child"))}
        if cfg.get("departures_path"):                                  # nested JSON
            for i, rec in enumerate(recs):
                p = prog_from(rec, f"row{i}")
                for d in _get(rec, cfg["departures_path"]) or []: p["departures"].append(dep_from(d, cfg.get("dep_fields", F)))
                progs[p["id"]] = p; order.append(p["id"])
        else:                                                            # flat: 1 แถว = 1 รอบ
            for i, rec in enumerate(recs):
                key = _get(rec, F.get("id")) if F.get("id") else f"row{i}"
                pid = str(key if key not in (None, "") else f"row{i}").strip()
                if pid not in progs: progs[pid] = prog_from(rec, pid); order.append(pid)
                progs[pid]["departures"].append(dep_from(rec, F))
        out = []
        for pid in order:
            p = progs[pid]
            if cfg.get("derive_end_from_days") and p["days"]:               # ทางเลือก: ฟีดไม่มีวันกลับ → คำนวณจาก "จำนวนวัน" (เปิดเองเท่านั้น ไม่เดาให้)
                for d in p["departures"]:
                    if d["start"] and not d["end"]: d["end"] = (date.fromisoformat(d["start"]) + __import__("datetime").timedelta(days=p["days"] - 1)).isoformat()
            # ไม่กรองแถวที่แปลงไม่ได้ที่นี่: ปล่อยให้ validate.clean รายงานเหตุผลให้เห็น (ไม่หายเงียบ ๆ)
            p["max_discount"] = max([round((1 - d["adult"] / d["adult_old"]) * 100) for d in p["departures"] if d["adult_old"]] or [0])
            out.append(p)
        return out

def make(cfg):
    if cfg.get("kind") == "auto_html":
        from . import auto_html; return auto_html.make(cfg)
    return Feed(cfg)
