"""ทดสอบ: ตรวจจับลิงก์ (CSV/JSON/Sheet/HTML), เกณฑ์ active/needs_review/failed, SSRF, ingest/user_sources (prepare/finalize กับ PostgREST จำลอง), CLI add-url"""
import json, os, pathlib, subprocess, sys, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "ingest")); res = []
def ok(n, c, x=""): res.append(c); print(("PASS " if c else "FAIL ") + n + (x and f"  — {x}")) 
os.environ["TF_ALLOW_PRIVATE_URLS"] = "1"
from tools import detect; import sources.common as C
def rows(n):
    h = "program_id,title,link,country,days,nights,depart,return,price,normal_price,seats_left\n"
    return h + "".join(f"P{i},ทัวร์ญี่ปุ่นทดสอบ {i} 5 วัน,https://ex.example/t/P{i},ญี่ปุ่น,5,3,2026-12-{10+i:02d},2026-12-{14+i:02d},{15000+i*500},{22000+i*500},{i+2}\n" for i in range(n))
def card(i): return f'<div class="tour-card"><h3><a href="/tour/{i}">ทัวร์เกาหลี โซล {i} วัน 4 คืน</a></h3><p>เกาหลีใต้</p><ul><li>10 ธ.ค. 2026 - 14 ธ.ค. 2026 <b>฿{17000+i*100:,}</b></li><li>17 ธ.ค. 2026 - 21 ธ.ค. 2026 <b>฿{18000+i*100:,}</b></li></ul></div>'
PAGES = {"/good.csv": ("text/csv", rows(5)), "/few.csv": ("text/csv", rows(2)), "/empty.html": ("text/html", "<html><body>" + "<p>ไม่มีอะไร</p>" * 40 + "</body></html>"),
         "/cards.html": ("text/html", "<html><body>" + "".join(card(i) for i in range(1, 7)) + "</body></html>"), "/redir": None,
         "/data.json": ("application/json", json.dumps([{"id": f"J{i}", "title": f"ทัวร์จีน {i} วัน", "url": f"https://ex.example/j/{i}", "country": "จีน", "start": f"2026-12-{10+i:02d}", "end": f"2026-12-{14+i:02d}", "price": 9000 + i} for i in range(4)]))}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/redir": self.send_response(302); self.send_header("Location", "http://127.0.0.1:1/secret"); self.end_headers(); return
        p = PAGES.get(self.path)
        if not p: self.send_response(404); self.end_headers(); return
        b = p[1].encode(); self.send_response(200); self.send_header("Content-Type", p[0] + "; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
srv = HTTPServer(("127.0.0.1", 8771), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); B = "http://127.0.0.1:8771"
r = detect.detect(B + "/good.csv", "ตัวอย่าง CSV"); ok("CSV ครบ 5 โปรแกรม → active", r["status"] == "active" and r["kind"] == "csv" and r["report"]["programs_ok"] == 5, str(r["reasons"]))
ok("ตัวอย่างที่แสดงตรงกับต้นฉบับ (ราคา/วันที่ไม่ถูกแก้)", r["samples"][0]["first"]["adult"] == 15000 and r["samples"][0]["first"]["start"] == "2026-12-10", str(r["samples"][:1]))
r = detect.detect(B + "/few.csv"); ok("CSV มี 2 โปรแกรม → needs_review (ไม่เปิดเอง)", r["status"] == "needs_review" and any("≥3" in x for x in r["reasons"]))
r = detect.detect(B + "/data.json"); ok("JSON → active หรือ needs_review แต่ไม่ failed และ kind=json", r["status"] in ("active", "needs_review") and r.get("kind") == "json", r["status"] + str(r["reasons"]))
r = detect.detect(B + "/cards.html"); ok("HTML การ์ดมีวัน+ราคารายรอบ → อ่านได้ ≥3 โปรแกรม", r.get("kind") == "auto_html" and r["report"].get("programs_ok", 0) >= 3, r["status"] + str(r["reasons"]) + str(r["report"].get("programs_ok")))
if r["samples"]: ok("HTML: ราคาที่อ่านได้ตรงกับหน้าต้นฉบับ", r["samples"][0]["first"]["adult"] in (17100, 18100), str(r["samples"][0]["first"]))
r = detect.detect(B + "/empty.html"); ok("หน้าที่ไม่มีข้อมูล → failed พร้อมเหตุผลภาษาไทย", r["status"] == "failed" and r["reasons"], str(r["reasons"]))
r = detect.detect(B + "/nope"); ok("404 → failed", r["status"] == "failed")
ok("แปลงลิงก์ Google Sheet เป็น CSV export", "export?format=csv" in detect.sheet_to_csv("https://docs.google.com/spreadsheets/d/ABC123/edit#gid=5") and "gid=5" in detect.sheet_to_csv("https://docs.google.com/spreadsheets/d/ABC123/edit#gid=5"))
# SSRF (ปิดโหมดทดสอบ)
os.environ.pop("TF_ALLOW_PRIVATE_URLS")
for u in ["http://127.0.0.1/x", "http://localhost:8000/", "http://169.254.169.254/latest/meta-data", "http://10.0.0.1/", "file:///etc/passwd", "ftp://example.com/", "http://user:pw@example.com/", "http://[::1]/"]:
    try: C.assert_public_url(u); ok("SSRF: ปฏิเสธ " + u, False)
    except ValueError: ok("SSRF: ปฏิเสธ " + u, True)
r = detect.detect("http://127.0.0.1:8771/good.csv"); ok("detect ปฏิเสธลิงก์ภายในเมื่อไม่ใช่โหมดทดสอบ", r["status"] == "failed" and not r["cfg"])
os.environ["TF_ALLOW_PRIVATE_URLS"] = "1"
# user_sources กับ PostgREST จำลอง
from ingest import user_sources as US
class DB:
    def __init__(s): s.t = {}; s.log = []
    def req(s, m, path, body=None, prefer=None):
        s.log.append((m, path))
        if m == "GET" and path.startswith("tf_sources?select=*"): return [dict(r) for r in s.t.values() if r.get("enabled", True)]
        if m == "GET": sid = urllib.parse.unquote(path.split("id=eq.")[1]); return [s.t[sid]] if sid in s.t else []
        if m == "PATCH": sid = urllib.parse.unquote(path.split("id=eq.")[1]); s.t[sid].update(body); return None
db = DB(); db.t = {"u_good": {"id": "u_good", "url": B + "/good.csv", "name": "ดี", "status": "pending", "enabled": True}, "u_few": {"id": "u_few", "url": B + "/few.csv", "status": "pending", "enabled": True},
                   "u_bad": {"id": "u_bad", "url": B + "/empty.html", "status": "pending", "enabled": True}, "u_off": {"id": "u_off", "url": B + "/good.csv", "status": "pending", "enabled": False}}
extra = US.prepare(db, builtin_names=["Tourkrub"], log=lambda *a: None)
ok("prepare: เปิดใช้เฉพาะแหล่งที่ผ่าน (active) ส่งเข้า pipeline", [c["id"] for c in extra] == ["u_good"] and extra[0]["user_supplied"] and extra[0]["name"] == "ดี", str([c["id"] for c in extra]))
ok("prepare: สถานะถูกบันทึก (active/needs_review/failed) และข้ามแหล่งที่ปิด", db.t["u_good"]["status"] == "active" and db.t["u_few"]["status"] == "needs_review" and db.t["u_bad"]["status"] == "failed" and db.t["u_off"]["status"] == "pending")
ok("prepare: needs_review ไม่ถูกดึงเข้า pipeline จนกว่าจะอนุมัติ", "u_few" not in [c["id"] for c in extra])
US.finalize(db, extra, {"u_good": {"ok": True, "programs": 5, "seconds": 0.2}}, log=lambda *a: None)
ok("finalize: บันทึก last_ok_at และจำนวนโปรแกรมรอบล่าสุด", db.t["u_good"]["last_ok_at"] and db.t["u_good"]["report"]["last_run"]["programs"] == 5)
US.finalize(db, extra, {"u_good": {"ok": False, "error": "timeout"}}, log=lambda *a: None); ok("finalize: บันทึกข้อผิดพลาด", db.t["u_good"]["last_error"] == "timeout")
db.t["u_few"]["status"] = "active"; e2 = US.prepare(db, log=lambda *a: None); ok("หลังอนุมัติ (active + config) → ถูกดึงในรอบถัดไป", "u_few" in [c["id"] for c in e2])
db2 = DB(); db2.t = {f"s{i}": {"id": f"s{i}", "url": B + "/good.csv", "status": "pending", "enabled": True} for i in range(6)}; US.prepare(db2, log=lambda *a: None)
ok("จำกัดตรวจลิงก์ใหม่ไม่เกิน 3 ต่อรอบ", sum(1 for r in db2.t.values() if r["status"] != "pending") == 3)
# CLI add-url (ในเครื่อง): ยังไม่เขียนอะไรถ้าไม่ผ่าน
import tempfile, shutil
tmp = pathlib.Path(tempfile.mkdtemp()); shutil.copy(R / "sources.json", tmp / "sources.json"); env = {**os.environ, "TF_SOURCES_CONFIG": str(tmp / "sources.json")}
run = lambda *a: subprocess.run([sys.executable, str(R / "tourfire.py"), "add-url", *a], cwd=R, capture_output=True, text=True, env=env)
before = (tmp / "sources.json").read_text("utf-8"); p = run(B + "/empty.html"); ok("add-url: ลิงก์ที่ใช้ไม่ได้ → exit≠0 และไม่แก้ sources.json", p.returncode != 0 and (tmp / "sources.json").read_text("utf-8") == before, p.stdout[-120:])
p = run(B + "/few.csv"); ok("add-url: needs_review ไม่เขียนถ้าไม่ใส่ --force", (tmp / "sources.json").read_text("utf-8") == before, p.stdout[-120:])
p = run(B + "/good.csv", "--name", "เอเจนซีทดสอบ"); c = json.loads((tmp / "sources.json").read_text("utf-8")); ok("add-url: ลิงก์ที่ผ่าน → เพิ่มใน feeds พร้อม user_supplied", p.returncode == 0 and any(f.get("user_supplied") and f["name"] == "เอเจนซีทดสอบ" for f in c["feeds"]), p.stdout[-150:] + p.stderr[-150:])
p = run(B + "/good.csv", "--name", "เอเจนซีทดสอบ"); ok("add-url: เพิ่มซ้ำไม่ซ้อน", len(json.loads((tmp / "sources.json").read_text("utf-8"))["feeds"]) == len(c["feeds"]), p.stdout[-100:])
print("TOTAL", len(res), "FAIL", res.count(False)); sys.exit(0 if all(res) else 1)
