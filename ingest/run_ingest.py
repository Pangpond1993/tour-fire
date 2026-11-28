"""ดึงข้อมูลจากทุกเว็บ 1 รอบ แล้วเขียนเข้า Supabase  (ใช้กับ GitHub Actions / cron / VPS)
   env: SUPABASE_URL, SUPABASE_SERVICE_KEY  [INGEST_INTERVAL_MIN=20]  [TF_DATA_DIR=โฟลเดอร์เก็บแคช]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pipeline, supabase_sync, user_sources

def main():
    for k in ("SUPABASE_URL", "SUPABASE_SERVICE_KEY"):
        if not os.environ.get(k): sys.exit(f"missing env {k}")
    db = supabase_sync.Supa(); prev = (db.req("GET", "tf_snapshots?select=payload&order=version.desc&limit=1") or [{}])[0].get("payload") or {}
    try: names = [pipeline.source_handle(m)[1].META["name"] for m in pipeline.SOURCES]
    except Exception: names = []
    try: extra = user_sources.prepare(db, names, log=lambda s: print(s, flush=True))     # ลิงก์ที่ผู้ดูแลวางไว้ในหน้าจัดการ
    except Exception as e: extra = []; print("user sources unavailable (ยังไม่ได้รัน migration 0002?):", e, flush=True)
    t0 = time.time(); progs, status, matches, quality = pipeline.run(log=lambda s: print(s, flush=True), force=os.environ.get("FORCE_FRESH") == "1", prev=prev.get("programs"), extra=extra)
    try: user_sources.finalize(db, extra, status)
    except Exception as e: print("finalize skipped:", e, flush=True)
    bad = [k for k, v in status.items() if not v.get("ok")]
    print(f"fetched {len(progs)} programs in {time.time() - t0:.0f}s; sources failed: {bad or 'none'}", flush=True)
    floor = int(os.environ.get("INGEST_MIN_PROGRAMS", 100))     # ตั้งต่ำลงได้ถ้าระบบของคุณมีโปรแกรมน้อยโดยธรรมชาติ (เช่นมีแค่ฟีด CSV)
    if len(progs) < floor: sys.exit(f"too few programs ({len(progs)} < {floor}) — refusing to overwrite the database with a broken run")   # กันข้อมูลว่างทับข้อมูลดี
    supabase_sync.push({"programs": progs, "status": status, "matches": matches, "quality": quality, "seconds": round(time.time() - t0, 1)}, int(os.environ.get("INGEST_INTERVAL_MIN", 20)))
    if bad: sys.exit(1)    # ให้ workflow แจ้งเตือนว่ามีแหล่งพัง (ข้อมูลของแหล่งอื่นยังถูกเขียนแล้ว)

if __name__ == "__main__": main()
