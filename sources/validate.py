"""ตรวจความถูกต้องของข้อมูลจากแหล่งใด ๆ ก่อนเข้าระบบ (ใช้กับทุกแหล่ง รวมแหล่งที่เพิ่มทีหลัง)
หลักการ: ไม่แก้ค่า ไม่เดาค่า — โปรแกรม/รอบที่ขาดสิ่งจำเป็นหรือเป็นไปไม่ได้จะถูกกัน (quarantine) พร้อมเหตุผลที่รายงานให้เห็น ไม่หายเงียบ ๆ
สิ่งจำเป็น: id, url (http/https), อย่างน้อย 1 รอบที่มี start (YYYY-MM-DD) และ adult (ราคา 1–999,999)"""
import re
from collections import Counter
from datetime import date

ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
def _iso(s):
    if not isinstance(s, str) or not ISO.match(s): return None
    try: return date.fromisoformat(s)
    except ValueError: return None

def check_program(p):
    """คืน (ok, reasons[], warnings[], cleaned_departures)"""
    why, warn = [], []
    if not str(p.get("id") or "").strip(): why.append("ไม่มี id")
    if not str(p.get("url") or "").startswith(("http://", "https://")): why.append("url ไม่ใช่ http/https")
    if not (str(p.get("title") or "").strip() or str(p.get("code") or "").strip()): warn.append("ไม่มีชื่อ (แสดงด้วยรหัสต้นทางแทน)")   # ไม่กัน: id + url ยืนยันโปรแกรมได้ และห้ามตัดข้อมูลจริงทิ้งเพียงเพราะขาดชื่อ
    if not (p.get("country_th") or p.get("country")): warn.append("ไม่ระบุประเทศ")
    ds, bad = [], Counter()
    for d in p.get("departures") or []:
        s, e = _iso(d.get("start")), _iso(d.get("end"))
        pr = d.get("adult")
        if s is None: bad["start ไม่ใช่วันที่ YYYY-MM-DD"] += 1; continue
        if e is None: bad["end ไม่ใช่วันที่ YYYY-MM-DD"] += 1; continue
        if not isinstance(pr, int) or isinstance(pr, bool) or not (0 < pr < 1_000_000): bad["ราคา (adult) ไม่ใช่จำนวนเต็ม 1–999,999"] += 1; continue
        if e < s: warn.append("วันกลับก่อนวันไป (เก็บตามต้นฉบับ ติดธง)")
        old = d.get("adult_old")
        if old is not None and (not isinstance(old, int) or isinstance(old, bool) or old <= 0): bad["adult_old ไม่ใช่จำนวนเต็มบวก"] += 1; continue
        sl = d.get("seats_left")
        if sl is not None and (not isinstance(sl, int) or sl < 0): bad["seats_left ไม่ใช่จำนวนเต็ม ≥0"] += 1; continue
        ds.append(d)
    if not ds: why.append("ไม่มีรอบเดินทางที่ถูกต้องเหลือ" + (f" ({', '.join(bad)})" if bad else ""))
    return (not why), why, warn, ds, bad

def clean(programs, source_id=""):
    """คืน (programs_ok, report) — report: ok, rejected, departures_rejected, reasons{เหตุผล: จำนวน}, examples[≤5], warnings{}"""
    out, reasons, warns, dep_rej, examples, seen = [], Counter(), Counter(), 0, [], set()
    for p in programs or []:
        ok, why, warn, ds, bad = check_program(p)
        pid = str(p.get("id") or "")
        if ok and pid in seen: ok, why = False, ["id ซ้ำในแหล่งเดียวกัน"]
        dep_rej += sum(bad.values())
        for w in warn: warns[w] += 1
        if not ok:
            for w in why: reasons[w] += 1
            if len(examples) < 5: examples.append({"id": pid, "title": str(p.get("title") or "")[:60], "why": why})
            continue
        seen.add(pid); q = dict(p); q["departures"] = ds; out.append(q)
    return out, {"ok": len(out), "rejected": sum(reasons.values()) if reasons else 0, "programs_in": len(programs or []), "departures_rejected": dep_rej,
                 "reasons": dict(reasons), "examples": examples, "warnings": dict(warns)}
