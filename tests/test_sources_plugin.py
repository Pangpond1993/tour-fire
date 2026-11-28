"""ทดสอบระบบแหล่งข้อมูลแบบเพิ่มทีหลัง: ฟีด CSV/JSON ตั้งค่าอย่างเดียว, ตัวตรวจ, scaffold, enable/disable, meta ส่งถึงหน้าเว็บ"""
import json, os, pathlib, subprocess, sys, tempfile
R = pathlib.Path(__file__).resolve().parent.parent; FX = R / "tests" / "fixtures"
res = []
def ok(n, c, x=""): res.append(c); print(("PASS " if c else "FAIL ") + n + (f"  — {x}" if x else ""))
tmp = pathlib.Path(tempfile.mkdtemp()); cfgp = tmp / "sources.json"
cfg = {"enabled": [], "excluded": [{"name": "X", "reason": "ทดสอบ"}], "country_aliases": {"ไต้หวันเกาะ": "ไต้หวัน"}, "feeds": [
  {"id": "agency_csv", "name": "Agency CSV", "kind": "csv", "url": (FX / "agency.csv").as_uri(), "site": "https://agency.example", "coverage": "ทดสอบ CSV", "ignore_robots": True,
   "fields": {"id": "program_id", "title": "title", "url": "link", "country": "country", "destination": "city", "days": "days", "nights": "nights", "airline": "airline", "direct": "direct", "no_shop": "no_shop",
              "start": "depart", "end": "return", "price": "price", "price_old": "normal_price", "seats": "seats_left", "status": "status"}},
  {"id": "partner_json", "name": "Partner JSON", "kind": "json", "url": (FX / "partner.json").as_uri(), "records_path": "data.items", "departures_path": "rounds", "ignore_robots": True,
   "fields": {"id": "code", "title": "name", "url": "page", "country": "dest.country", "destination": "dest.city", "days": "duration.days", "nights": "duration.nights", "airline": "flight.airline", "direct": "flight.direct"},
   "dep_fields": {"start": "go", "end": "back", "price": "thb", "price_old": "was", "seats": "left"}}]}
cfgp.write_text(json.dumps(cfg, ensure_ascii=False), "utf-8")
os.environ["TF_SOURCES_CONFIG"] = str(cfgp); os.environ["TF_DATA_DIR"] = str(tmp)
sys.path.insert(0, str(R)); import pipeline as P
ok("pipeline อ่านรายชื่อแหล่งจาก sources.json (ไม่ต้องแก้โค้ด)", P.SOURCES == ["feed:agency_csv", "feed:partner_json"], str(P.SOURCES))
progs, st, matches, q = P.run(log=lambda *_: None)
by = {}
for p in progs: by.setdefault(p["source"], []).append(p)
ok("ฟีด CSV: โปรแกรมที่ถูกต้อง 2 (A1, A2) — แถวเสีย 3 โปรแกรมถูกกัน", len(by.get("Agency CSV", [])) == 2, str({k: len(v) for k, v in by.items()}))
v = st["agency_csv"].get("validation", {})
ok("รายงานเหตุผลที่กัน (วันที่เสีย/ไม่มีลิงก์/ราคาไม่ใช่ตัวเลข) ไม่หายเงียบ", v.get("rejected") == 3 and any("url" in r for r in v.get("reasons", {})) and any("ไม่มีรอบเดินทางที่ถูกต้อง" in r for r in v.get("reasons", {})), json.dumps(v.get("reasons"), ensure_ascii=False)[:200])
a1 = next(p for p in progs if p["id"] == "A1")
ok("แปลงวันที่ พ.ศ. dd/mm/yyyy → ISO ค.ศ., ราคา ฿25,900 → 25900, ราคาเดิม/ที่นั่งถูกต้อง", [d["start"] for d in a1["departures"]] == ["2026-12-10", "2026-12-17"] and a1["departures"][0]["price"] == 25900 and a1["departures"][0]["price_old"] == 39900 and a1["departures"][0]["seats_left"] == 3)
ok("ไม่เดาค่า: รอบที่ไม่มีราคาเดิมคงเป็นไม่มี", a1["departures"][1]["price_old"] is None)
a2 = next(p for p in progs if p["id"] == "A2"); ok("สถานะ 'เต็ม' → full และถูกเก็บไว้ (ไม่ลบ)", a2["departures"][0]["seat"] == "full")
ok("ประเทศถูกจัดกลุ่ม: เกาหลีใต้→เกาหลี", a2["country"] == "เกาหลี")
pj = by.get("Partner JSON", []); ok("ฟีด JSON ซ้อน (nested): 2 โปรแกรม 3 รอบ + ใช้ dot-path ได้", len(pj) == 2 and sum(len(p["departures"]) for p in pj) == 3 and pj[0]["airline"] == "EVA Air" and pj[0]["direct"] is True)
ok("แหล่งใหม่เข้าระบบทั้งสายเดียวกับเดิม: คะแนน/ป้าย/ค่า region ถูกคำนวณ", all("rank" in p and p.get("region") for p in progs))
ok("meta ของแหล่งส่งถึงหน้าเว็บ (sources_meta + excluded จาก config)", {m["name"] for m in q["sources_meta"]} == {"Agency CSV", "Partner JSON"} and q["excluded"][0]["name"] == "X")
ok("status มีชื่อแสดงผลของแหล่ง", st["agency_csv"]["name"] == "Agency CSV")
# แหล่งที่ไม่มีไฟล์/พัง: ไม่ล้มทั้งรอบ
cfg["feeds"].append({"id": "broken", "name": "Broken", "kind": "csv", "url": "file:///nonexistent.csv", "fields": {"id": "a"}, "ignore_robots": True}); cfgp.write_text(json.dumps(cfg, ensure_ascii=False), "utf-8")
os.environ["TF_SOURCES_CONFIG"] = str(cfgp)
r2 = subprocess.run([sys.executable, "-c", "import pipeline as P; p,s,m,q=P.run(log=lambda *_:None); print(len(p), s['broken']['ok'], s['agency_csv']['ok'], s['partner_json']['ok'])"], cwd=R, capture_output=True, text=True, env={**os.environ})
ok("แหล่งที่พังไม่ล้มทั้งรอบ (แหล่งอื่นยังทำงาน) และฟีดที่ไม่ผ่านตรวจเกินครึ่งถูกติดธง ok=false", r2.stdout.split()[:4] == ["4", "False", "False", "True"], r2.stdout.strip() + r2.stderr[-200:])
# CLI: scaffold / check / enable
env = {**os.environ, "TF_SOURCES_CONFIG": str(cfgp)}; run = lambda *a: subprocess.run([sys.executable, str(R / "tourfire.py"), *a], cwd=R, capture_output=True, text=True, env=env)
r = run("check", "partner_json"); ok("tourfire check: ฟีดที่ถูกต้อง → ผ่าน exit 0 + สรุป + ตารางความครบของฟิลด์", r.returncode == 0 and "โปรแกรมที่ผ่าน" in r.stdout and "สายการบิน" in r.stdout and "เปิดใช้ได้" in r.stdout, r.stdout[-260:].replace("\n", " | "))
r = run("check", "agency_csv"); ok("tourfire check: ฟีดที่ข้อมูลเสียเกิน 20% → ไม่ผ่าน exit 1 พร้อมเหตุผลที่กัน", r.returncode == 1 and "กันเพราะ" in r.stdout and "ยังไม่ควรเปิดใช้" in r.stdout, r.stdout[-200:].replace("\n", " | "))
r = run("check", "broken"); ok("tourfire check แหล่งพัง → exit code ≠ 0 พร้อมสาเหตุ", r.returncode != 0 and ("ผิดพลาด" in r.stdout + r.stderr), (r.stdout + r.stderr)[-160:].replace("\n", " | "))
r = run("sources"); ok("tourfire sources: แสดงรายการที่เปิด/ปิด/ถูกยกเว้น", "agency_csv" in r.stdout and "ถูกยกเว้น" in r.stdout)
r = run("disable", "broken"); r2 = run("sources"); ok("tourfire disable: ปิดแหล่งใน sources.json", r.returncode == 0 and "broken" in r2.stdout and "ปิด" in r2.stdout)
r = run("new-source", "demo_site", "--name", "Demo Site", "--site", "https://demo.example", "--out", str(tmp / "sources")); gen = tmp / "sources" / "demo_site.py"
ok("tourfire new-source: สร้างแม่แบบโมดูลพร้อม META/fetch/คำอธิบาย", r.returncode == 0 and gen.exists() and "META" in gen.read_text("utf-8") and "def fetch" in gen.read_text("utf-8"), r.stdout[-200:])
ns = {}; exec(compile(gen.read_text("utf-8").replace("from . import common as C", "import sys; sys.path.insert(0, %r); from sources import common as C" % str(R)), str(gen), "exec"), ns)
ok("แม่แบบที่สร้างรันได้ทันที (fetch คืนรายการว่างตามที่ตั้งใจ จนกว่าจะเขียนตัวแยกข้อมูล)", ns["META"]["name"] == "Demo Site" and ns["fetch"]() == [])
print("TOTAL", len(res), "FAIL", res.count(False)); sys.exit(0 if all(res) else 1)
