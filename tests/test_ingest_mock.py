"""ทดสอบ ingest/supabase_sync.push() กับเซิร์ฟเวอร์จำลอง PostgREST (ในหน่วยความจำ): ลำดับการเขียน, สรุปการอัปเดต, ประวัติราคา, heartbeat เมื่อไม่มีการเปลี่ยน"""
import copy, json, sys, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, "."); sys.path.insert(0, "ingest")
import pipeline, store, supabase_sync as ss

DB = {"tf_snapshots": [], "tf_live": [{"id": 1, "version": 0}], "tf_programs": {}, "tf_departures": {}, "tf_price_changes": [], "tf_events": [], "tf_runs": []}; LOG = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _do(self, m):
        u = urllib.parse.urlparse(self.path); t = u.path.split("/rest/v1/")[1]; q = urllib.parse.parse_qs(u.query)
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "null"); LOG.append((m, t, len(body) if isinstance(body, list) else 1))
        assert self.headers["apikey"] == "svc" and self.headers["Authorization"] == "Bearer svc"
        out = None
        if m == "GET" and t == "tf_snapshots":
            out = sorted(DB["tf_snapshots"], key=lambda r: -r["version"])[:1]
            out = [{"version": r["version"], "payload": r["payload"]} for r in out]
        elif m == "POST":
            rows = body if isinstance(body, list) else [body]
            if t == "tf_snapshots": DB["tf_snapshots"] += rows
            elif t == "tf_programs": [DB["tf_programs"].__setitem__(r["key"], r) for r in rows]
            elif t == "tf_departures": [DB["tf_departures"].__setitem__(r["id"], r) for r in rows]
            else: DB[t] += rows
        elif m == "PATCH":
            if t == "tf_live": DB["tf_live"][0].update(body)
            elif t in ("tf_programs", "tf_departures"): [r.update(body) for r in DB[t].values()]
        elif m == "DELETE":
            lt = int(q["version"][0].split(".")[1]); DB["tf_snapshots"] = [r for r in DB["tf_snapshots"] if r["version"] >= lt]
        d = json.dumps(out).encode() if out is not None else b""
        self.send_response(200); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
    do_GET = lambda s: s._do("GET"); do_POST = lambda s: s._do("POST"); do_PATCH = lambda s: s._do("PATCH"); do_DELETE = lambda s: s._do("DELETE")
srv = HTTPServer(("127.0.0.1", 8765), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
db = ss.Supa("http://127.0.0.1:8765", "svc"); R = []
def ok(n, c, x=""): R.append(c); print(("PASS " if c else "FAIL ") + n + (f"  — {x}" if x else ""))

snap = store.load_latest(); base = snap["programs"]
st = lambda progs: {"programs": progs, "status": {"a": {"ok": True}}, "matches": snap["matches"], "quality": snap["quality"], "seconds": 1.0}
r1 = ss.push(st(base), 20, db, log=lambda *_: None)
ok("รอบแรก: เขียน snapshot v1 + ตารางวิเคราะห์ + ประวัติราคาฐาน", r1["changed"] and r1["version"] == 1 and len(DB["tf_snapshots"]) == 1 and len(DB["tf_programs"]) == len(base), json.dumps(r1))
ok("รอบแรก: tf_live ถูกอัปเดตเป็นลำดับสุดท้าย (หลัง snapshot)", LOG[-1][:2] == ("PATCH", "tf_live") and [i for i, l in enumerate(LOG) if l[1] == "tf_snapshots" and l[0] == "POST"][0] < len(LOG) - 1)
ok("รอบแรก: update_log เป็น 'ชุดข้อมูลแรก'", DB["tf_snapshots"][0]["payload"]["update_log"][0]["first"] is True)
n0 = len(LOG)
r2 = ss.push(st(base), 20, db, log=lambda *_: None)
ok("ข้อมูลเหมือนเดิม: ไม่เขียน snapshot ซ้ำ (heartbeat เท่านั้น)", not r2["changed"] and len(DB["tf_snapshots"]) == 1 and [l[:2] for l in LOG[n0:]][-1] == ("PATCH", "tf_live") and not any(l[1] == "tf_snapshots" and l[0] == "POST" for l in LOG[n0:]), str([l[:2] for l in LOG[n0:]]))
new = copy.deepcopy(base); gone = [new.pop(0), new.pop(0)]
np_ = copy.deepcopy(base[5]); np_["key"] = "X:new1"; np_["title"] = "ใหม่"; new.append(np_)
dd = [d for d in new[10]["departures"] if d["seat"] != "full" and not d.get("dup")][0]; dd["price"] -= 1000
for d in new[10]["departures"]:
    if d["start"] == dd["start"] and d is not dd: d["price"] = max(d["price"], dd["price"] + 500)
r3 = ss.push(st(new), 20, db, log=lambda *_: None)
lg = DB["tf_snapshots"][-1]["payload"]["update_log"]
ok("รอบเปลี่ยน: version 2 + update_log เพิ่ม 1 รายการ (รวม 2)", r3["version"] == 2 and len(lg) == 2 and lg[0]["changed"], json.dumps(lg[0]["counts"]))
ok("สรุปนับถูก: ใหม่ 1 · หาย 2 · ราคาลด 1", lg[0]["counts"]["programs_new"] == 1 and lg[0]["counts"]["programs_gone"] == 2 and lg[0]["counts"]["price_drops"] == 1)
ok("tf_price_changes บันทึกเฉพาะที่ราคาเปลี่ยน/ใหม่ (ไม่ใช่ทุกแถว)", 0 < r3["price_changes"] < 400, str(r3["price_changes"]))
ok("tf_programs: โปรแกรมที่หายถูกปิด (active=false) ไม่ถูกลบ", all(DB["tf_programs"][g["key"]]["active"] is False for g in gone) and DB["tf_programs"]["X:new1"]["active"] is True)
ok("เก็บ snapshot ย้อนหลังไม่เกิน 3 รุ่น", len(DB["tf_snapshots"]) <= 3)
ok("tf_runs มี summary ของแต่ละรอบ", len(DB["tf_runs"]) == 2 and DB["tf_runs"][1]["summary"]["counts"]["programs_new"] == 1)
print("TOTAL", len(R), "FAIL", R.count(False)); sys.exit(0 if all(R) else 1)
