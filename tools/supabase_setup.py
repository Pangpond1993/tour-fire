"""ตรวจ/ติดตั้งฐานข้อมูล Supabase:   python tourfire.py supabase-check [--apply]
--apply ใช้ได้เมื่อมี DATABASE_URL (Supabase → Project Settings → Database → Connection string) และเครื่องมี psql"""
import json, os, pathlib, shutil, subprocess, sys, urllib.request, urllib.error
ROOT = pathlib.Path(__file__).resolve().parent.parent
MIGS = sorted((ROOT / "supabase" / "migrations").glob("*.sql"))
MIG = MIGS[0]
def _get(url, key, path):
    r = urllib.request.Request(f"{url.rstrip('/')}/rest/v1/{path}", headers={"apikey": key, "Authorization": "Bearer " + key})
    try: return urllib.request.urlopen(r, timeout=20).status, ""
    except urllib.error.HTTPError as e: return e.code, e.read().decode("utf-8", "ignore")[:200]
    except Exception as e: return 0, str(e)[:160]
def check():
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_KEY")
    if not url or not key: print("ผิดพลาด: ยังไม่ได้ตั้ง SUPABASE_URL และ SUPABASE_SERVICE_KEY (ใส่ในไฟล์ .env)"); return 2
    code, body = _get(url, key, "tf_live?select=id&limit=1")
    if code == 200:
        c2, _ = _get(url, key, "tf_sources?select=id&limit=1")
        if c2 != 200: print("! มีตารางหลักแล้ว แต่ยังไม่มีตารางแหล่งข้อมูล (tf_sources) → รัน migration 0002 (python tourfire.py supabase-check --apply)"); return 3
        print("✓ เชื่อมต่อ Supabase ได้ และพบตารางของ TOUR FIRE แล้ว — พร้อมรัน `python tourfire.py ingest`"); return 0
    if code == 0: print("ผิดพลาด: เชื่อมต่อไม่ได้ —", body); return 2
    if code in (401, 403): print("ผิดพลาด: คีย์ไม่ถูกต้อง/ไม่มีสิทธิ์ (ต้องเป็น service_role key)"); return 2
    print(f"! เชื่อมต่อได้ แต่ยังไม่มีตาราง (HTTP {code}) → ต้องรัน migration หนึ่งครั้ง"); return 3
def apply():
    dbu = os.environ.get("DATABASE_URL")
    if not dbu or not shutil.which("psql"):
        print("วิธีที่ 1 (ง่ายสุด): เปิด Supabase → SQL Editor → วางไฟล์ตามลำดับ", ", ".join(m.name for m in MIGS), "ทีละไฟล์ → Run (ทำครั้งเดียว รันซ้ำได้ปลอดภัย)")
        print("วิธีที่ 2: ตั้ง DATABASE_URL ใน .env และติดตั้ง psql แล้วรันคำสั่งนี้ด้วย --apply"); return 2
    for m in MIGS:
        r = subprocess.run(["psql", dbu, "-v", "ON_ERROR_STOP=1", "-q", "-f", str(m)], capture_output=True, text=True)
        if r.returncode: print(f"ผิดพลาด: apply {m.name} ไม่สำเร็จ\n", r.stderr[-400:]); return 1
    print("✓ สร้างตารางเรียบร้อย"); return check()
