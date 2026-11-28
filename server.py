"""เซิร์ฟเวอร์ TOUR FIRE: ดึงข้อมูลเบื้องหลังเป็นรอบ + REST + Server-Sent Events
API v2 เพิ่มฟิลด์เท่านั้น (additive): /api/deals ยังคงฟิลด์เดิมครบ  เพิ่ม schema_version, matches, quality
  GET /                  หน้าเว็บ (dist/live.html)
  GET /api/deals         ข้อมูลทั้งหมด (gzip + ETag)
  GET /api/status        สถานะแหล่งข้อมูล/เวลา (เบา)
  GET /api/quality       รายงานคุณภาพข้อมูล
  GET /api/history?key=&start=   ประวัติราคาจริงของรอบเดินทาง (บันทึกเมื่อราคาเปลี่ยนเท่านั้น)
  GET /events            SSE: hello | running | update | tick
  POST /api/refresh      กดอัปเดตเอง: ดึงใหม่ทันที (หน้ารายการสด, หน้ารายละเอียดอายุ ≤30 นาที) · จำกัด 1 ครั้ง/2 นาที · ตอบ started|running|throttled
รัน:  python3 server.py [--port 8000] [--interval 600]"""
import argparse, gzip, hashlib, json, os, pathlib, queue, sqlite3, threading, time, traceback
from datetime import datetime, timezone, timedelta
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import pipeline, store

ROOT = pathlib.Path(__file__).parent
lock = threading.Lock(); subs = set(); wake = threading.Event(); last_manual = [0.0]; MANUAL_MIN_GAP = 120
KEYS = ("schema_version", "version", "updated", "next_run", "running", "programs", "status", "events", "runs", "matches", "quality", "update_log")
state = {"schema_version": pipeline.SCHEMA_VERSION, "version": 0, "updated": None, "next_run": None, "running": False, "programs": [], "status": {},
         "events": [], "runs": 0, "hash": "", "matches": {}, "quality": {}, "update_log": [], "manual": None}
_cache = {}

def utcnow(plus=0): return (datetime.now(timezone.utc) + timedelta(seconds=plus)).isoformat(timespec="seconds")

def publish(msg):
    for q in list(subs):
        try: q.put_nowait(msg)
        except queue.Full: pass

def refresh(force=False):
    with lock:
        if state["running"]: return
        state["running"] = True
    publish({"type": "running"})
    try:
        t0 = time.time(); prev_progs, prev_ts = state["programs"], state["updated"]
        progs, status, matches, quality = pipeline.run(log=lambda s: print(time.strftime("%H:%M:%S"), s, flush=True), force=force, prev=prev_progs)
        ev = pipeline.diff(state["programs"], progs) if state["programs"] else []
        h = hashlib.md5(json.dumps([progs, matches], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        now = utcnow(); changed = h != state["hash"]
        summary = pipeline.summarize(prev_progs, progs, status, now, prev_ts, round(time.time() - t0, 1)); summary["manual"] = bool(force)
        with lock:
            state.update(programs=progs, status=status, updated=now, runs=state["runs"] + 1, hash=h, matches=matches, quality=quality)
            if summary["changed"] or (summary["first"] and not state["update_log"]): state["update_log"] = ([summary] + state["update_log"])[:30]   # เก็บเฉพาะรอบที่มีการเปลี่ยนแปลงจริง
            if changed: state["version"] += 1
            for e in ev: e["ts"] = now
            state["events"] = (ev + state["events"])[:200]
            _cache.clear()
        if changed:
            for e in ev: e["ts"] = now
            new_rows, total = store.record_changes(progs, now); store.add_events(ev)
            with lock: snap = dict(state)
            n = store.save_run(snap, now)
            print(f"[{now}] db: {n} departures saved, history +{new_rows} (total {total})", flush=True)
        print(f"[{now}] refresh #{state['runs']}: {len(progs)} programs, {sum(p['is_fire'] for p in progs)} fire, {len(ev)} changes, changed={changed}", flush=True)
        publish({"type": "update", "version": state["version"], "updated": now, "changes": len(ev), "summary_changed": summary["changed"], "counts": summary["counts"], "manual": bool(force)})
    except Exception:
        traceback.print_exc()
    finally:
        with lock: state["running"] = False

def loop(interval):
    force = False
    while True:
        refresh(force=force)
        state["next_run"] = utcnow(interval)
        publish({"type": "tick", "next_run": state["next_run"]})
        wake.clear(); force = wake.wait(interval)        # ถูกปลุกก่อนครบเวลา = มีคนกดปุ่ม Update → รอบถัดไปดึงใหม่ทันที (force)

def body_of(name):
    ck = (name, state["version"], state["updated"], state["running"])
    if ck not in _cache:
        with lock:
            if name == "deals": o = {k: state[k] for k in KEYS}
            elif name == "status": o = {k: state[k] for k in ("schema_version", "version", "updated", "next_run", "running", "status", "runs")}
            else: o = state["quality"]
            _cache.clear(); _cache[ck] = json.dumps(o, ensure_ascii=False).encode()
    return _cache[ck]

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        if urlparse(self.path).path != "/api/refresh": return self._send(404, b"not found", "text/plain")
        now = time.time()
        if state["running"]: return self._send(200, json.dumps({"status": "running"}).encode(), "application/json")
        gap = MANUAL_MIN_GAP - (now - last_manual[0])
        if gap > 0: return self._send(429, json.dumps({"status": "throttled", "retry_after": int(gap) + 1}).encode(), "application/json")   # ป้องกันรบกวนเว็บต้นทาง
        last_manual[0] = now; state["manual"] = utcnow(); wake.set(); publish({"type": "running"})
        self._send(202, json.dumps({"status": "started"}).encode(), "application/json")
    def _send(self, code, body, ctype, etag=None):
        gz = "gzip" in self.headers.get("Accept-Encoding", "") and len(body) > 1024
        if gz: body = gzip.compress(body, 5)
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-cache")
        if gz: self.send_header("Content-Encoding", "gzip")
        if etag: self.send_header("ETag", etag)
        self.send_header("Vary", "Accept-Encoding"); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path); p = u.path; qs = parse_qs(u.query)
        if p in ("/", "/index.html"):
            f = ROOT / "dist" / "live.html"
            return self._send(200, f.read_bytes(), "text/html; charset=utf-8") if f.exists() else self._send(404, b"run build.py first", "text/plain")
        if p == "/api/deals":
            etag = f'W/"{state["version"]}-{state["updated"]}"'
            if self.headers.get("If-None-Match") == etag: self.send_response(304); self.send_header("ETag", etag); self.end_headers(); return
            return self._send(200, body_of("deals"), "application/json; charset=utf-8", etag)
        if p == "/api/status": return self._send(200, body_of("status"), "application/json; charset=utf-8")
        if p == "/api/health":
            ok = bool(state["updated"]); return self._send(200 if ok else 503, json.dumps({"ok": ok, "version": state["version"], "updated": state["updated"], "running": state["running"], "db": store.counts()}).encode(), "application/json")
        if p == "/api/quality": return self._send(200, body_of("quality"), "application/json; charset=utf-8")
        if p == "/api/history":
            k, s = (qs.get("key") or [""])[0], (qs.get("start") or [""])[0]
            rows = store.history(k, s)
            return self._send(200, json.dumps({"key": k, "start": s, "points": [{"ts": a, "price": b, "price_old": o} for a, b, o in rows]}, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        if p == "/events":
            q = queue.Queue(maxsize=50); subs.add(q)
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Cache-Control", "no-cache"); self.end_headers()
            try:
                self.wfile.write(b"retry: 3000\n\n"); self.wfile.write(f"data: {json.dumps({'type': 'hello', 'version': state['version'], 'updated': state['updated'], 'next_run': state['next_run'], 'running': state['running']})}\n\n".encode()); self.wfile.flush()
                while True:
                    try: m = q.get(timeout=20); self.wfile.write(f"data: {json.dumps(m, ensure_ascii=False)}\n\n".encode())
                    except queue.Empty: self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
            except Exception: pass
            finally: subs.discard(q)
            return
        self._send(404, b"not found", "text/plain")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000))); ap.add_argument("--interval", type=int, default=int(os.environ.get("REFRESH_INTERVAL", 600))); a = ap.parse_args()
    s0 = store.load_latest()                      # กู้ข้อมูลล่าสุดจากฐานข้อมูลหลังรีสตาร์ท (ผู้ใช้เห็นข้อมูลทันทีระหว่างรอรอบดึงใหม่)
    if s0 and s0.get("schema_version") == pipeline.SCHEMA_VERSION:
        state.update({k: s0[k] for k in s0 if k in state}); state["running"] = False; state["hash"] = ""; print(f"restored v{state['version']} from db ({state['updated']})", flush=True)
    threading.Thread(target=loop, args=(a.interval,), daemon=True).start()
    print(f"http://localhost:{a.port}  (refresh every {a.interval}s)", flush=True)
    ThreadingHTTPServer(("0.0.0.0", a.port), H).serve_forever()
