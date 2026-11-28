"""ตรวจแหล่งข้อมูลก่อนเปิดใช้: ดึง 1 รอบ → ตรวจรูปแบบ → สรุปความครบของฟิลด์   python tourfire.py check <id>"""
import importlib, json, sys, time, pathlib, os
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from tools import cfg

def handle(sid):
    c = cfg.load(); fd = next((f for f in c.get("feeds", []) if f["id"] == sid), None)
    if fd:
        from sources import feed; return feed.make(fd)
    try: return importlib.import_module("sources." + sid)
    except ModuleNotFoundError: raise SystemExit(f"ผิดพลาด: ไม่พบแหล่ง '{sid}' (ใช้ `tourfire.py sources` ดูรายการ)")

def run(sid):
    from sources import validate, common as C
    mod = handle(sid); meta = getattr(mod, "META", {}) or {}
    print(f"แหล่ง: {meta.get('name', sid)}  ({meta.get('kind', '?')})  {meta.get('site', '')}")
    if meta.get("site", "").startswith("http"):
        r = C.robots_allowed(meta["site"]); print("robots.txt:", {True: "อนุญาตให้เก็บหน้าแรก (ตรวจ URL จริงที่ใช้เองด้วย)", False: "ไม่อนุญาต! — อย่าเปิดใช้จนกว่าจะตรวจข้อกำหนด", None: "ดึง robots.txt ไม่ได้ — ตรวจเอง"}[r])
    t0 = time.time()
    try: raw = mod.fetch()
    except Exception as e: print(f"ผิดพลาด: fetch() ล้มเหลว — {e}"); return 1
    ok, rep = validate.clean(raw, sid); dt = time.time() - t0
    deps = [d for p in ok for d in p["departures"]]
    print(f"ดึงได้ {rep['programs_in']} โปรแกรมใน {dt:.1f} วินาที")
    print(f"โปรแกรมที่ผ่าน: {len(ok)}   ถูกกัน: {rep['rejected']}   รอบเดินทางที่ผ่าน: {len(deps)}   รอบที่ถูกกัน: {rep['departures_rejected']}")
    for r, n in rep["reasons"].items(): print(f"  กันเพราะ: {r} × {n}")
    for e in rep["examples"][:3]: print(f"    ตัวอย่าง id={e['id']} {e['title']} → {'; '.join(e['why'])}")
    for w, n in rep["warnings"].items(): print(f"  เตือน: {w} × {n}")
    if ok:
        pct = lambda f, items: round(100 * sum(1 for x in items if f(x)) / max(1, len(items)))
        print("ความครบของข้อมูล (ฟิลด์ที่เว็บต้นทางให้มาจริง):")
        for lab, f, items in [("ประเทศ", lambda p: p.get("country_th") or p.get("country"), ok), ("จำนวนวัน", lambda p: p.get("days"), ok), ("จำนวนคืน", lambda p: p.get("nights"), ok), ("สายการบิน", lambda p: p.get("airline"), ok),
                              ("ไฮไลท์", lambda p: p.get("highlights"), ok), ("ราคาเดิม (รอบ)", lambda d: d.get("adult_old"), deps), ("จำนวนที่นั่ง (รอบ)", lambda d: d.get("seats_left") is not None, deps)]:
            print(f"  {lab:<20}{pct(f, items):>4}%")
        print("วันออกเดินทาง:", min(d["start"] for d in deps), "→", max(d["start"] for d in deps), "| ราคา:", min(d["adult"] for d in deps), "–", max(d["adult"] for d in deps))
        p = ok[0]; print("ตัวอย่าง:", json.dumps({k: p.get(k) for k in ("id", "title", "url", "country_th", "days")}, ensure_ascii=False), "รอบแรก", p["departures"][0]["start"], p["departures"][0]["adult"])
    bad = (not ok) or rep["rejected"] > 0.2 * max(1, rep["programs_in"])
    print("ผล:", "ผิดพลาด — ยังไม่ควรเปิดใช้" if bad else "ผ่าน — เปิดใช้ได้ด้วย `python tourfire.py enable " + sid + "`"); return 1 if bad else 0
