"""สร้างไฟล์ที่ใช้งานจริงจาก src/  ->  dist/
   live.html          หน้าที่เซิร์ฟเวอร์ (server.py) เสิร์ฟ ต่อ /api/deals + /events
   tour-fire.html     ไฟล์ HTML เดี่ยว ฝังข้อมูลสแนปช็อต เปิดได้โดยดับเบิลคลิก (ไม่ต้องมีเซิร์ฟเวอร์)
   artifact/          หน้า + deals.json สำหรับเผยแพร่เป็นไฟล์คงที่
   ../cloudflare/public/index.html  หน้าสำหรับ Cloudflare Pages + Supabase (โหมด supabase)
   ใช้:  python3 build.py [--state ไฟล์.json]  (ค่าเริ่มต้นอ่าน snapshot ล่าสุดจากฐานข้อมูล)"""
import argparse, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).parent; SRC = ROOT / "src"; DIST = ROOT / "dist"

def read(p): return (SRC / p).read_text("utf-8")
def assemble(shell, data=None, remote=False):
    css = "\n".join(read(f"css/{n}.css") for n in ("tokens", "base", "ui", "pages"))
    js = "\n".join(f.read_text("utf-8") for f in sorted((SRC / "js").glob("*.js")))
    h = read("index.html").replace("@@CSS@@", css).replace("@@JS@@", js)
    h = h.replace("@@SHELL@@", shell).replace("@@SRC@@", ' data-src="deals.json"' if remote else "")
    h = h.replace("@@HEAD@@", "")
    h = h.replace("@@DATA@@", f'<script id="data" type="application/json">{data}</script>' if data else "")
    return h

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--state", default=""); a = ap.parse_args()
    DIST.mkdir(exist_ok=True); (DIST / "artifact").mkdir(exist_ok=True)
    (DIST / "live.html").write_text(assemble("live"), "utf-8")
    cf = ROOT / "cloudflare" / "public"; cf.mkdir(parents=True, exist_ok=True)       # Cloudflare Pages (โหมด supabase): index.html + config.js
    (cf / "index.html").write_text(assemble("supabase").replace('<script>\n', '<script src="/config.js"></script>\n<script>\n', 1), "utf-8")
    st = None
    if a.state and pathlib.Path(a.state).exists(): st = json.loads(pathlib.Path(a.state).read_text("utf-8"))
    else:                                   # ค่าเริ่มต้น: snapshot ล่าสุดในฐานข้อมูล (store.py)
        sys.path.insert(0, str(ROOT)); import store; st = store.load_latest()
    if st:
        keep = ("schema_version", "version", "updated", "next_run", "running", "programs", "status", "events", "runs", "matches", "quality")
        raw = json.dumps({k: st.get(k) for k in keep}, ensure_ascii=False, separators=(",", ":"))
        (DIST / "tour-fire.html").write_text(assemble("standalone", raw.replace("</", "<\\/")), "utf-8")
        (DIST / "artifact" / "deals.json").write_text(raw, "utf-8")
        page = assemble("remote", None, True)
        # เผยแพร่เป็นอาร์ติแฟกต์: ห้ามมี doctype/html/head/body — แปลงเป็นเนื้อหาล้วน + ตั้ง shell ด้วยสคริปต์
        body = re.sub(r"<!doctype html>\s*<html[^>]*>\s*<head>", "", page)
        body = body.replace("</head>", "").replace("<body>", "").replace("</body>", "").replace("</html>", "")
        body = re.sub(r'<meta charset="utf-8">\s*<meta name="viewport"[^>]*>', '<meta name="claude:viewport-fit-sides" content="cover">\n<script>document.documentElement.dataset.shell="remote";document.documentElement.dataset.src="deals.json"</script>', body)
        (DIST / "artifact" / "index.html").write_text(body, "utf-8")
        print("built: live.html, tour-fire.html, artifact/", {p.name: p.stat().st_size // 1024 for p in DIST.rglob("*") if p.is_file()}, "KB")
    else: print("built: live.html (no state file yet)")

if __name__ == "__main__": main()
