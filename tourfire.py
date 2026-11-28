#!/usr/bin/env python3
"""TOUR FIRE — คำสั่งเดียวสำหรับทุกอย่าง (ไม่ต้องติดตั้งแพ็กเกจเพิ่ม ใช้ Python 3.10+)

เริ่มใช้งาน        python tourfire.py start            สร้างหน้าเว็บ + รันเซิร์ฟเวอร์ (http://localhost:8000) ดึงข้อมูลอัตโนมัติ
ตรวจความพร้อม      python tourfire.py doctor
แหล่งข้อมูล        python tourfire.py sources          ดูรายการ (เปิด/ปิด/ถูกยกเว้น)
                   python tourfire.py new-source ID --name "ชื่อ" --site https://...   สร้างแม่แบบโมดูลใหม่
                   python tourfire.py check ID         ทดลองดึง + ตรวจรูปแบบ + ความครบของข้อมูล ก่อนเปิดใช้
                   python tourfire.py add-url URL     วางลิงก์ (CSV/JSON/Google Sheet/หน้าเว็บ) ให้ระบบตรวจจับ ตรวจ และเพิ่มให้เอง
                   python tourfire.py enable ID | disable ID
Supabase/Cloudflare python tourfire.py supabase-check [--apply] | cloudflare-config | ingest
อื่น ๆ             python tourfire.py build | serve | test"""
import argparse, os, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(ROOT))

def load_env(f=ROOT / ".env"):
    """อ่าน .env แบบง่าย (KEY=VALUE, # คอมเมนต์) — ไม่ทับตัวแปรที่ตั้งไว้แล้วในระบบ"""
    if not f.exists(): return
    for line in f.read_text("utf-8").splitlines():
        line = line.split("  #")[0].strip()
        if not line or line.startswith("#") or "=" not in line: continue
        k, v = line.split("=", 1); k, v = k.strip(), v.split(" #")[0].strip().strip('"').strip("'")
        if v and k not in os.environ: os.environ[k] = v

def build(): import build as B; B.main() if hasattr(B, "main") else None
def py(*a): return subprocess.call([sys.executable, *a], cwd=ROOT)

def cmd_sources(a):
    from tools import cfg; import importlib
    c = cfg.load(); en = set(c.get("enabled", [])); feeds = {f["id"]: f for f in c.get("feeds", [])}
    print("แหล่งข้อมูล"); 
    for sid in cfg.module_ids():
        try: m = importlib.import_module("sources." + sid); nm = m.META["name"]
        except Exception: nm = "(โหลดไม่ได้)"
        print(f"  [{'เปิด' if sid in en else 'ปิด'}] {sid:<14} {nm:<22} โมดูล Python")
    for fid, f in feeds.items(): print(f"  [{'เปิด' if f.get('enabled', True) else 'ปิด'}] {fid:<14} {f.get('name', fid):<22} ฟีด {f.get('kind', 'csv')}")
    print("ถูกยกเว้น (ยังไม่มีข้อมูล):")
    for e in c.get("excluded", []): print(f"  - {e['name']}: {e['reason']}")
    return 0
def main():
    load_env()
    ap = argparse.ArgumentParser(prog="tourfire", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="cmd")
    for n in ("start", "build", "serve", "ingest", "doctor", "sources", "cloudflare-config", "test"): sub.add_parser(n)
    s = sub.add_parser("supabase-check"); s.add_argument("--apply", action="store_true")
    for n in ("check", "enable", "disable"): sub.add_parser(n).add_argument("id")
    u = sub.add_parser("add-url"); u.add_argument("url"); u.add_argument("--name", default=""); u.add_argument("--force", action="store_true"); u.add_argument("--remote", action="store_true")
    n = sub.add_parser("new-source"); n.add_argument("id"); n.add_argument("--name", default=""); n.add_argument("--site", default=""); n.add_argument("--out", default=str(ROOT / "sources"))
    a, rest = ap.parse_known_args()
    if a.cmd in (None,): ap.print_help(); return 0
    if a.cmd == "build": return py("build.py", *rest)
    if a.cmd == "serve": return py("server.py", *rest)
    if a.cmd == "start": py("build.py"); print("\nเปิด http://localhost:%s  (รอบดึงข้อมูลแรกใช้เวลา ~3–6 นาที ระหว่างนั้นแสดงข้อมูลที่กู้จากฐานข้อมูล)\n" % os.environ.get("PORT", "8000")); return py("server.py", *rest)
    if a.cmd == "ingest": return py("ingest/run_ingest.py")
    if a.cmd == "doctor": from tools import doctor; return doctor.run()
    if a.cmd == "sources": return cmd_sources(a)
    if a.cmd == "check": from tools import check; return check.run(a.id)
    if a.cmd in ("enable", "disable"):
        from tools import cfg; cfg.set_enabled(a.id, a.cmd == "enable"); print(("เปิด" if a.cmd == "enable" else "ปิด") + f"แหล่ง {a.id} แล้ว (แก้ใน {cfg.path().name}) — รอบดึงข้อมูลถัดไปจะใช้ค่าใหม่; เซิร์ฟเวอร์ที่รันอยู่ต้องรีสตาร์ท"); return 0
    if a.cmd == "new-source":
        from tools import scaffold; f = scaffold.create(a.id, a.name, a.site, a.out)
        print(f"สร้าง {f} แล้ว\nขั้นถัดไป:\n  1) เปิดไฟล์ เขียนตัวแยกข้อมูลใน fetch()  (ดู docs/ADD-A-SOURCE.md)\n  2) python tourfire.py check {a.id}\n  3) python tourfire.py enable {a.id}"); return 0
    if a.cmd == "add-url":
        from tools import detect, cfg
        if a.remote:                                           # ส่งเข้า Supabase (tf_sources) ให้ตัวดึงข้อมูลรอบถัดไปตรวจและเปิดให้เอง
            import json, urllib.request
            u, k = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_KEY")
            if not (u and k): print("ผิดพลาด: ต้องตั้ง SUPABASE_URL และ SUPABASE_SERVICE_KEY (ไฟล์ .env)"); return 2
            sid = detect.slug(a.url, a.name or None); body = json.dumps({"id": sid, "url": a.url, "name": a.name or None}).encode()
            req = urllib.request.Request(u.rstrip("/") + "/rest/v1/tf_sources?on_conflict=id", data=body, method="POST", headers={"apikey": k, "Authorization": "Bearer " + k, "Content-Type": "application/json", "Prefer": "resolution=ignore-duplicates,return=minimal"})
            try: urllib.request.urlopen(req, timeout=20); print(f"✓ เพิ่มลิงก์เข้าฐานข้อมูลแล้ว (id={sid}) สถานะ pending — ตัวดึงข้อมูลรอบถัดไปจะตรวจและเปิดให้เอง (หรือรัน `python tourfire.py ingest` ทันที)"); return 0
            except Exception as e: print("ผิดพลาด:", e); return 1
        r = detect.detect(a.url, a.name or None); detect.explain(r)
        if r["status"] == "failed": return 1
        if r["status"] == "needs_review" and not a.force: print("\nยังไม่บันทึกลง sources.json (ผลยังไม่ถึงเกณฑ์) — ตรวจตัวอย่างข้างบนแล้วถ้ามั่นใจใช้ --force"); return 1
        c = cfg.load(); fd = {k: v for k, v in r["cfg"].items() if k != "user_supplied"}; fd["user_supplied"] = True
        c.setdefault("feeds", []); c["feeds"] = [f for f in c["feeds"] if f["id"] != fd["id"]] + [fd]; cfg.save(c)
        print(f"\n✓ บันทึกเป็นฟีด '{fd['id']}' ใน {cfg.path().name} แล้ว — รอบดึงข้อมูลถัดไปจะดึงเอง (เซิร์ฟเวอร์ที่รันอยู่ต้องรีสตาร์ท) ปิดได้ด้วย `python tourfire.py disable {fd['id']}`"); return 0
    if a.cmd == "supabase-check": from tools import supabase_setup as S; return S.apply() if a.apply else S.check()
    if a.cmd == "cloudflare-config": from tools import cloudflare; return cloudflare.write()
    if a.cmd == "test":
        rc = 0
        for t in ("test_carryover.py", "test_budget.py", "test_ingest_mock.py", "test_sources_plugin.py", "test_tools.py"): rc |= py(f"tests/{t}")
        return rc
if __name__ == "__main__": sys.exit(main() or 0)
