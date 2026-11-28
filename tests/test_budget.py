"""แหล่งที่ค้าง (ไม่ตอบ) ต้องไม่ลากทั้งรอบ: ข้ามเมื่อเกินงบเวลา แล้วใช้ข้อมูลรอบก่อนของแหล่งนั้น"""
import os, sys, time, types
os.environ["SOURCE_BUDGET"] = "2"; sys.path.insert(0, ".")
import pipeline as P
from datetime import date, timedelta
D = lambda n: (date.today() + timedelta(days=n)).isoformat()
prog = lambda s, i: {"source": s, "id": f"{s}{i}", "url": "https://x", "title": f"ทัวร์จีน {s}{i}", "country_th": "จีน", "days": 5, "nights": 4, "departures": [{"start": D(9), "end": D(13), "adult": 9000, "adult_old": 15000, "seat": "available", "fire": True}]}
HANG = {"on": False}
def hang():
    if HANG["on"]: time.sleep(60)
    return [prog("Hung", i) for i in range(5)]
for n, f in (("fastsrc", lambda: [prog("Fast", i) for i in range(5)]), ("hung", hang)):
    m = types.ModuleType(n); m.fetch = f; sys.modules[n] = m
P.SOURCES = ["fastsrc", "hung"]; prev, *_ = P.run(log=lambda *_: None)
HANG["on"] = True; t = time.time(); cur, st, _, _ = P.run(prev=prev, log=lambda *_: None); dt = time.time() - t
R = [dt < 8, st["hung"]["ok"] is False and "เกินเวลา" in st["hung"]["error"] and st["hung"].get("stale"), sum(1 for p in cur if p["source"] == "Hung") == 5 and sum(1 for p in cur if p["source"] == "Fast") == 5]
print("run finished in %.1fs (budget 2s, source sleeps 60s)" % dt, "| status:", st["hung"]); print("PASS" if all(R) else "FAIL", R); sys.exit(0 if all(R) else 1)
