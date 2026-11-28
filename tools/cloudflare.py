"""เขียน cloudflare/public/config.js จากตัวแปรสภาพแวดล้อม (ไม่ต้องแก้ไฟล์เอง) พร้อมกันพลาด: ปฏิเสธ service_role key"""
import base64, json, os, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
def role_of(jwt):
    try: p = jwt.split(".")[1]; return json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))).get("role")
    except Exception: return None
def write(path=None):
    url, key = os.environ.get("SUPABASE_URL", "").strip(), os.environ.get("SUPABASE_ANON_KEY", "").strip()
    if not re.fullmatch(r"https://[a-z0-9]+\.supabase\.co/?", url): print("ผิดพลาด: SUPABASE_URL ต้องเป็นรูปแบบ https://<ref>.supabase.co"); return 2
    if key.count(".") != 2 and not key.startswith("sb_publishable_"): print("ผิดพลาด: SUPABASE_ANON_KEY ไม่ใช่คีย์ที่ถูกต้อง (anon/publishable)"); return 2
    if role_of(key) == "service_role" or key.startswith("sb_secret_"): print("ผิดพลาด: นี่คือ service_role/secret key — ห้ามใส่ในหน้าเว็บ ใช้ anon (publishable) key เท่านั้น"); return 2
    refresh = os.environ.get("TF_REFRESH", "0") == "1"
    f = pathlib.Path(path) if path else ROOT / "cloudflare" / "public" / "config.js"; f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f"""// สร้างโดย `tourfire.py cloudflare-config` — anon/publishable key เปิดเผยได้ (RLS อ่านอย่างเดียว) ห้ามใส่ service_role
window.TF_CONFIG = {{
  supabaseUrl: {json.dumps(url.rstrip('/'))},
  supabaseAnonKey: {json.dumps(key)},
  refresh: {str(refresh).lower()},
  useProxy: true
}};
""", "utf-8"); print("✓ เขียน", f); return 0
