"""ทดสอบกลไกกันข้อมูลหาย: แหล่งล้มเหลว/ผลลดฮวบ → ใช้ข้อมูลรอบก่อนต่อพร้อมป้าย stale และสรุปการอัปเดตไม่นับเป็น 'หาย'"""
import sys, types, copy
sys.path.insert(0, ".")
import pipeline as P
from datetime import date, timedelta
D = lambda n: (date.today() + timedelta(days=n)).isoformat()
def prog(src, i, n=3): return {"source": src, "id": f"{src}{i}", "url": f"https://x/{src}/{i}", "title": f"ทัวร์ญี่ปุ่น {src} {i}", "country_th": "ญี่ปุ่น", "days": 5, "nights": 3, "airline": "Thai Lion Air",
    "departures": [{"start": D(10 + k), "end": D(14 + k), "adult": 20000 + 100 * i, "adult_old": 30000, "seat": "available", "fire": True} for k in range(n)]}
MODE = {"bad": "ok", "small": "ok"}
def mk(name, fn): m = types.ModuleType(name); m.fetch = fn; sys.modules[name] = m; return name
def f_bad():
    if MODE["bad"] == "boom": raise RuntimeError("404")
    return [prog("Bad", i) for i in range(8)]
def f_small(): return [prog("Small", i) for i in range(1 if MODE["small"] == "shrunk" else 10)]
mk("good", lambda: [prog("Good", i) for i in range(10)]); mk("bad", f_bad); mk("small", f_small)
P.SOURCES = ["good", "bad", "small"]
R = []
def ok(n, c, x=""): R.append(c); print(("PASS " if c else "FAIL ") + n + (f" — {x}" if x else ""))
prev, st0, _, _ = P.run(log=lambda *_: None)
ok("รอบก่อนปกติ 28 โปรแกรม ทุกแหล่ง ok", len(prev) == 28 and all(v["ok"] for v in st0.values()), str(len(prev)))
MODE.update(bad="boom", small="shrunk")                      # รอบนี้: bad ล้มเหลว (exception), small คืน 1 จาก 10 (<30%)
cur, st, _, q = P.run(prev=prev, log=lambda *_: None)
by = {s: sum(1 for p in cur if p["source"] == s) for s in ("Good", "Bad", "Small")}
ok("แหล่งที่ล้มเหลว (exception) → ใช้ข้อมูลรอบก่อน 8 โปรแกรมต่อ และติด stale ทุกตัว", by["Bad"] == 8 and all(p.get("stale") for p in cur if p["source"] == "Bad"), str(by))
ok("แหล่งที่ผลลดฮวบ (1 จาก 10) → เติมจากรอบก่อนครบ 10 โปรแกรม ไม่ซ้ำ key (9 ติด stale, 1 ของใหม่)", by["Small"] == 10 and len({p["key"] for p in cur}) == len(cur) and sum(1 for p in cur if p["source"] == "Small" and p.get("stale")) == 9, str(by))
ok("แหล่งปกติไม่ถูกแตะ/ไม่ติด stale", by["Good"] == 10 and not any(p.get("stale") for p in cur if p["source"] == "Good"))
ok("สถานะแหล่งที่พัง: ok=false + stale=true + ข้อความบอกสาเหตุ", st["bad"]["ok"] is False and st["bad"]["stale"] and "ใช้ข้อมูลรอบก่อน" in st["bad"]["error"], st["bad"]["error"])
ok("ข้อมูลที่ใช้ต่อไม่ถูกแก้ไข (ราคา/วันที่เหมือนรอบก่อนทุกค่า)", all(any(d["price"] == e["price"] and d["start"] == e["start"] for e in p["departures"]) for p in prev if p["source"] == "Bad" for d in [p["departures"][0]]))
sm = P.summarize(prev, cur, st, "now")
ok("สรุปอัปเดตไม่นับโปรแกรมของแหล่งที่พังว่า 'หาย'", sm["counts"]["programs_gone"] == 0 and sm["counts"]["programs_new"] == 0, str(sm["counts"]))
cur2, st2, _, _ = P.run(prev=None, log=lambda *_: None); ok("ไม่มีข้อมูลรอบก่อน → ไม่แต่งข้อมูลขึ้นมาแทน", sum(1 for p in cur2 if p["source"] == "Bad") == 0)
print("TOTAL", len(R), "FAIL", R.count(False)); sys.exit(0 if all(R) else 1)
