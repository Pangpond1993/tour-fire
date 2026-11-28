"""ตรวจความพร้อมของระบบทั้งหมดก่อนใช้งาน   python tourfire.py doctor"""
import importlib, json, os, pathlib, shutil, sys, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from tools import cfg

def run(network=True):
    rows = []
    def add(level, msg, fix=""): rows.append((level, msg, fix))
    add("ok" if sys.version_info >= (3, 10) else "bad", f"Python {sys.version.split()[0]}", "ต้องใช้ Python 3.10 ขึ้นไป")
    try:
        c = cfg.load(); add("ok", f"sources.json: เปิด {len(c.get('enabled', []))} โมดูล + {sum(1 for f in c.get('feeds', []) if f.get('enabled', True))} ฟีด")
    except Exception as e: add("bad", f"sources.json อ่านไม่ได้: {e}"); c = {"enabled": [], "feeds": []}
    for sid in c.get("enabled", []):
        try:
            m = importlib.import_module("sources." + sid); assert callable(getattr(m, "fetch", None)), "ไม่มี fetch()"; assert getattr(m, "META", None), "ไม่มี META"
            add("ok", f"แหล่ง {sid}: โหลดได้ ({m.META.get('name')})")
        except Exception as e: add("bad", f"แหล่ง {sid}: {e}", f"แก้ sources/{sid}.py หรือ python tourfire.py disable {sid}")
    for f in c.get("feeds", []):
        miss = [k for k in ("id", "url", "kind", "fields") if not f.get(k)]
        add("bad" if miss else "ok", f"ฟีด {f.get('id')}: " + (f"ขาด {', '.join(miss)}" if miss else "ตั้งค่าครบ"), "ดู docs/ADD-A-SOURCE.md")
    live = ROOT / "dist" / "live.html"; add("ok" if live.exists() else "warn", "dist/live.html " + ("พร้อม" if live.exists() else "ยังไม่ได้สร้าง"), "python tourfire.py build")
    d = pathlib.Path(os.environ.get("TF_DATA_DIR", ROOT))
    try: d.mkdir(parents=True, exist_ok=True); (d / ".w").write_text("x"); (d / ".w").unlink(); add("ok", f"โฟลเดอร์ข้อมูลเขียนได้: {d}")
    except Exception as e: add("bad", f"โฟลเดอร์ข้อมูลเขียนไม่ได้: {e}")
    sup = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_KEY"), os.environ.get("SUPABASE_ANON_KEY")
    add("ok" if all(sup) else "warn", "ตัวแปร Supabase (URL, SERVICE_KEY, ANON_KEY): " + ("ครบ" if all(sup) else "ยังไม่ครบ — ใช้ได้เฉพาะโหมดเซิร์ฟเวอร์เดี่ยว"), "คัดลอก .env.example เป็น .env แล้วกรอก")
    cj = (ROOT / "cloudflare" / "public" / "config.js")
    if cj.exists(): add("warn" if "YOUR" in cj.read_text("utf-8") else "ok", "cloudflare/public/config.js " + ("ยังเป็นค่าตัวอย่าง" if "YOUR" in cj.read_text("utf-8") else "ตั้งค่าแล้ว"), "python tourfire.py cloudflare-config")
    add("ok" if shutil.which("psql") else "warn", "psql " + ("พบ (ใช้ apply migration อัตโนมัติได้)" if shutil.which("psql") else "ไม่พบ — วาง SQL ใน Supabase SQL Editor แทน"))
    add("ok" if shutil.which("npx") else "warn", "npx/wrangler " + ("พบ" if shutil.which("npx") else "ไม่พบ — ต้องมี Node.js เพื่อ deploy ด้วย wrangler"))
    if network:
        for sid in c.get("enabled", []):
            try:
                site = importlib.import_module("sources." + sid).META["site"]; r = urllib.request.urlopen(urllib.request.Request(site, headers={"User-Agent": "FireTourAggregator/0.1"}), timeout=12); add("ok", f"เข้าถึง {site} ได้ ({r.status})")
            except Exception as e: add("warn", f"เข้าถึงเว็บของ {sid} ไม่ได้ตอนนี้: {str(e)[:60]}")
    icon = {"ok": "✓", "warn": "!", "bad": "✗"}
    for lv, msg, fix in rows: print(f" {icon[lv]} {msg}" + (f"\n     → {fix}" if fix and lv != "ok" else ""))
    bad = sum(1 for r in rows if r[0] == "bad"); print(f"\nสรุป: {len(rows)} รายการ · ผิดพลาด {bad} · เตือน {sum(1 for r in rows if r[0] == 'warn')}"); return 1 if bad else 0
