"""แหล่งข้อมูลที่ผู้ดูแลวางลิงก์เข้ามา (ตาราง tf_sources): ตรวจจับ → ตรวจคุณภาพ → เปิดใช้เอง/รอตรวจ → ดึงข้อมูลทุกรอบ → บันทึกสถานะกลับ"""
import os, sys, urllib.parse
from datetime import datetime, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tools import detect

MAX_DETECT_PER_RUN = 3          # จำกัดจำนวนลิงก์ใหม่ที่ตรวจต่อรอบ (แต่ละลิงก์ใช้เวลาและเป็นภาระของเว็บต้นทาง)
MAX_ACTIVE = 30                 # จำกัดจำนวนแหล่งที่ผู้ใช้เพิ่มได้ต่อระบบ (กันใช้ทรัพยากรเกินจำเป็น)
now = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
q = lambda s: urllib.parse.quote(str(s), safe="")

def _patch(db, sid, body): db.req("PATCH", f"tf_sources?id=eq.{q(sid)}", body, "return=minimal")

def prepare(db, builtin_names=(), log=print):
    """คืนรายการ cfg ของแหล่งที่เปิดใช้ (dict) เพื่อส่งให้ pipeline.run(extra=...)"""
    rows = db.req("GET", "tf_sources?select=*&enabled=eq.true&order=added_at") or []; extra, used, detected = [], set(builtin_names), 0
    for r in rows:
        cfg, st = r.get("config"), r.get("status")
        if st == "pending" or (st in ("active", "needs_review") and not cfg):
            if detected >= MAX_DETECT_PER_RUN: continue
            detected += 1; log(f"detect {r['id']}: {r['url']}")
            try: res = detect.detect(r["url"], r.get("name"))
            except Exception as e: res = {"status": "failed", "reasons": [f"ตัวตรวจจับล้มเหลว: {e}"], "report": {}, "samples": [], "cfg": None}
            upd = {"kind": res.get("kind"), "status": res["status"], "config": res.get("cfg"), "last_check_at": now(),
                   "report": {**(res.get("report") or {}), "reasons": res["reasons"], "samples": res["samples"]}, "last_error": ("; ".join(res["reasons"])[:400] if res["status"] != "active" else None)}
            _patch(db, r["id"], upd); r.update(upd); log(f"  → {res['status']}")
        if r.get("status") == "active" and r.get("config") and len(extra) < MAX_ACTIVE:
            cfg = dict(r["config"]); cfg["id"] = r["id"]; nm = (r.get("name") or cfg.get("name") or r["id"]).strip()
            while nm in used: nm += " (2)"                                    # ชื่อแหล่งต้องไม่ซ้ำ (ใช้เป็นส่วนหนึ่งของรหัสโปรแกรม)
            used.add(nm); cfg["name"] = nm; cfg["user_supplied"] = True; extra.append(cfg)
    return extra

def finalize(db, extra, status, log=print):
    """บันทึกผลการดึงรอบนี้กลับลงตาราง (ดึงสำเร็จเมื่อไหร่ / ผิดพลาดอะไร)"""
    for c in extra:
        s = status.get(c["id"]) or {}; body = {"last_check_at": now()}
        if s.get("ok"): body.update(last_ok_at=now(), last_error=None)
        else: body["last_error"] = (s.get("error") or "ไม่ทราบสาเหตุ")[:400]
        run = {"programs": s.get("programs"), "seconds": s.get("seconds"), "validation": s.get("validation")}
        try: cur = (db.req("GET", f"tf_sources?select=report&id=eq.{q(c['id'])}") or [{}])[0].get("report") or {}
        except Exception: cur = {}
        cur["last_run"] = run; body["report"] = cur
        try: _patch(db, c["id"], body)
        except Exception as e: log(f"finalize {c['id']} failed: {e}")
