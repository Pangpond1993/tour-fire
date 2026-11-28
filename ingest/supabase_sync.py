"""เขียนผลการดึงข้อมูลเข้า Supabase ผ่าน PostgREST (ใช้ไลบรารีมาตรฐานล้วน)  ต้องใช้ SUPABASE_URL + SUPABASE_SERVICE_KEY (คีย์ service_role — ห้ามใส่ในหน้าเว็บ)
ลำดับ: snapshot → ตารางวิเคราะห์ → ประวัติราคา/เหตุการณ์ → tf_live (ท้ายสุด เพื่อให้ไคลเอนต์ที่ได้รับแจ้งไปโหลด snapshot ที่เขียนเสร็จแล้ว)"""
import gzip, hashlib, json, os, sys, time, urllib.request, urllib.error, urllib.parse
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pipeline, store

class Supa:
    def __init__(self, url=None, key=None):
        self.url = (url or os.environ["SUPABASE_URL"]).rstrip("/"); self.key = key or os.environ["SUPABASE_SERVICE_KEY"]
    def req(self, method, path, body=None, prefer=None, retries=3):
        data = None if body is None else json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
        h = {"apikey": self.key, "Authorization": "Bearer " + self.key, "Content-Type": "application/json"}
        if prefer: h["Prefer"] = prefer
        for i in range(retries):
            try:
                r = urllib.request.urlopen(urllib.request.Request(f"{self.url}/rest/v1/{path}", data=data, method=method, headers=h), timeout=120)
                t = r.read(); return json.loads(t) if t else None
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf-8", "ignore")[:300]
                if e.code in (429, 500, 502, 503, 504) and i < retries - 1: time.sleep(2 * (i + 1)); continue
                raise RuntimeError(f"{method} {path} -> {e.code}: {msg}")
            except Exception:
                if i == retries - 1: raise
                time.sleep(2 * (i + 1))
    def upsert(self, table, rows, conflict, chunk=500):
        for i in range(0, len(rows), chunk): self.req("POST", f"{table}?on_conflict={conflict}", rows[i:i + chunk], "resolution=merge-duplicates,return=minimal")
    def insert(self, table, rows, chunk=500):
        for i in range(0, len(rows), chunk): self.req("POST", table, rows[i:i + chunk], "return=minimal")

def cheapest(progs):
    """ราคาต่ำสุดต่อ (โปรแกรม, วันออกเดินทาง) — ตรรกะเดียวกับ store.record_changes"""
    cur = {}
    for p in progs:
        for d in p["departures"]:
            if d.get("dup"): continue
            k = (p["key"], d["start"])
            if k not in cur or d["price"] < cur[k][0]: cur[k] = (d["price"], d["price_old"])
    return cur

def content_hash(state): return hashlib.md5(json.dumps([state["programs"], state["matches"]], sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def push(state, interval_min=20, db=None, log=print):
    """state = {programs,status,matches,quality,events?}  คืนสรุปสิ่งที่เขียน"""
    db = db or Supa(); now = datetime.now(timezone.utc); nowi = now.isoformat(timespec="seconds"); nxt = (now + timedelta(minutes=interval_min)).isoformat(timespec="seconds")
    prev = db.req("GET", "tf_snapshots?select=version,payload&order=version.desc&limit=1") or []
    prev_payload = prev[0]["payload"] if prev else None; prev_ver = prev[0]["version"] if prev else 0
    h = content_hash(state); out = {"changed": False}
    summary = pipeline.summarize(prev_payload["programs"] if prev_payload else None, state["programs"], state["status"], nowi, prev_payload["updated"] if prev_payload else None, state.get("seconds"))
    if prev_payload and prev_payload.get("hash") == h:                         # ไม่มีอะไรเปลี่ยน: แค่ยืนยันว่าระบบยังทำงาน (ไม่เขียน snapshot 5 MB ซ้ำ)
        db.req("PATCH", "tf_live?id=eq.1", {"updated": nowi, "running": False, "next_run": nxt, "status": state["status"]}, "return=minimal")
        log("no change; heartbeat only"); return out
    ver = prev_ver + 1; progs = state["programs"]
    events = pipeline.diff(prev_payload["programs"], progs) if prev_payload else []
    for e in events: e["ts"] = nowi
    payload = {"schema_version": pipeline.SCHEMA_VERSION, "version": ver, "updated": nowi, "next_run": nxt, "running": False, "programs": progs, "status": state["status"],
               "events": (events + (prev_payload or {}).get("events", []))[:200], "update_log": (([summary] if summary["changed"] or summary["first"] else []) + (prev_payload or {}).get("update_log", []))[:30], "runs": (prev_payload or {}).get("runs", 0) + 1, "matches": state["matches"], "quality": state["quality"], "hash": h}
    db.req("POST", "tf_snapshots", {"version": ver, "updated": nowi, "payload": payload}, "return=minimal")           # 1) snapshot
    # 2) ตารางวิเคราะห์
    db.req("PATCH", "tf_departures?active=eq.true", {"active": False}, "return=minimal"); db.req("PATCH", "tf_programs?active=eq.true", {"active": False}, "return=minimal")
    db.upsert("tf_programs", [{"key": p["key"], "source": p["source"], "source_id": p["id"], "url": p["url"], "title": p["title"], "country": p["country"], "region": p["region"], "destination": p["destination"],
        "code": p.get("code"), "days": p.get("days"), "nights": p.get("nights"), "airline": p.get("airline"), "direct": p["direct"], "no_shop": p["no_shop"], "highlights": p.get("highlights"),
        "hotels": p.get("hotels") or [], "last_seen": nowi, "active": True} for p in progs], "key")
    seen = {}
    for p in progs:
        for d in p["departures"]:
            i = store.dep_id(p["key"], d)
            seen[i] = {"id": i, "program_key": p["key"], "start": d["start"], "end": d["end"], "price": d["price"], "price_old": d["price_old"], "discount": d["discount"], "seat": d["seat"],
                       "seats_left": d.get("seats_left"), "fire": d["fire"], "dup": bool(d.get("dup")), "flags": ",".join(d.get("flags", [])), "rank": d.get("rank"), "last_seen": nowi, "active": True}
    db.upsert("tf_departures", list(seen.values()), "id", 1000)
    # 3) ประวัติราคา (เทียบกับ snapshot ก่อนหน้า) + เหตุการณ์ + ประวัติรอบ
    before = cheapest(prev_payload["programs"]) if prev_payload else {}
    rows = [{"ts": nowi, "key": k[0], "start": k[1], "price": v[0], "price_old": v[1]} for k, v in cheapest(progs).items() if before.get(k, (None,))[0] != v[0]]
    db.insert("tf_price_changes", rows, 1000)
    if events: db.insert("tf_events", [{k: e.get(k) for k in ("ts", "type", "title", "country", "source", "start", "price", "was", "url")} for e in events])
    db.insert("tf_runs", [{"ts": nowi, "version": ver, "programs": len(progs), "departures": sum(len(p["departures"]) for p in progs), "fire": sum(1 for p in progs if p["is_fire"]),
                           "status": state["status"], "quality": state["quality"].get("normalize", {}), "summary": summary}])
    db.req("DELETE", f"tf_snapshots?version=lt.{ver - 2}", None, "return=minimal")                                       # เก็บ 3 รุ่นล่าสุด
    db.req("PATCH", "tf_live?id=eq.1", {"version": ver, "updated": nowi, "running": False, "next_run": nxt, "status": state["status"]}, "return=minimal")   # 4) แจ้ง Realtime เป็นลำดับสุดท้าย
    out.update(changed=True, version=ver, programs=len(progs), departures=len(seen), price_changes=len(rows), events=len(events)); log(json.dumps(out)); return out
