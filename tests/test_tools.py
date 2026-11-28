"""ทดสอบเครื่องมือ: cloudflare-config (กัน service_role), supabase-check (กับ PostgREST จำลอง), --apply (กับ Postgres จริงถ้ามี), doctor, .env loader"""
import base64, json, os, pathlib, shutil, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
R = pathlib.Path(__file__).resolve().parent.parent; res = []
def ok(n, c, x=""): res.append(c); print(("PASS " if c else "FAIL ") + n + (f"  — {x}" if x else ""))
def jwt(role): b = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("="); return f"{b({'alg':'HS256'})}.{b({'role':role})}.sig"
tf = lambda *a, env=None: subprocess.run([sys.executable, str(R / "tourfire.py"), *a], cwd=R, capture_output=True, text=True, env={**os.environ, **(env or {})})
tmp = pathlib.Path(tempfile.mkdtemp())
# cloudflare-config
sys.path.insert(0, str(R)); from tools import cloudflare as CF
e = {"SUPABASE_URL": "https://abcdefgh.supabase.co", "SUPABASE_ANON_KEY": jwt("anon"), "TF_REFRESH": "1"}
os.environ.update(e); out = tmp / "config.js"; rc = CF.write(out)
ok("cloudflare-config เขียน config.js จาก env (anon key) พร้อม refresh:true", rc == 0 and 'supabaseUrl: "https://abcdefgh.supabase.co"' in out.read_text("utf-8") and "refresh: true" in out.read_text("utf-8"))
os.environ["SUPABASE_ANON_KEY"] = jwt("service_role"); out2 = tmp / "bad.js"; rc = CF.write(out2)
ok("cloudflare-config ปฏิเสธ service_role key (กันหลุดลงหน้าเว็บ) และไม่สร้างไฟล์", rc == 2 and not out2.exists())
os.environ["SUPABASE_ANON_KEY"] = "sb_secret_xxxx"; ok("ปฏิเสธ sb_secret_ key", CF.write(out2) == 2)
os.environ["SUPABASE_ANON_KEY"] = jwt("anon"); os.environ["SUPABASE_URL"] = "http://evil.example"; ok("ปฏิเสธ URL ที่ไม่ใช่ https://*.supabase.co", CF.write(out2) == 2)
# supabase-check กับ PostgREST จำลอง
STATE = {"tables": False}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.headers.get("apikey") != "good": self.send_response(401); self.end_headers(); return
        if self.path.startswith("/rest/v1/tf_live") or self.path.startswith("/rest/v1/tf_sources"): code, body = (200, b"[]") if STATE["tables"] else (404, b'{"code":"PGRST205"}')
        else: code, body = 404, b""
        self.send_response(code); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
srv = HTTPServer(("127.0.0.1", 8766), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
env = {"SUPABASE_URL": "http://127.0.0.1:8766", "SUPABASE_SERVICE_KEY": "good"}
r = tf("supabase-check", env=env); ok("supabase-check: ยังไม่มีตาราง → exit 3 + บอกให้รัน migration", r.returncode == 3 and "migration" in r.stdout, r.stdout.strip()[:100])
STATE["tables"] = True; r = tf("supabase-check", env=env); ok("supabase-check: มีตารางแล้ว → exit 0", r.returncode == 0 and "พร้อมรัน" in r.stdout)
r = tf("supabase-check", env={**env, "SUPABASE_SERVICE_KEY": "bad"}); ok("supabase-check: คีย์ผิด → exit 2 พร้อมข้อความ", r.returncode == 2 and "คีย์ไม่ถูกต้อง" in r.stdout)
r = tf("supabase-check", env={"SUPABASE_URL": "", "SUPABASE_SERVICE_KEY": ""}); ok("supabase-check: ไม่ตั้ง env → บอกให้ใส่ .env", r.returncode == 2 and ".env" in r.stdout)
r = tf("supabase-check", "--apply", env={**env, "DATABASE_URL": ""}); ok("--apply ไม่มี DATABASE_URL → แสดงวิธีทำเอง (วางใน SQL Editor)", r.returncode == 2 and "SQL Editor" in r.stdout)
# --apply กับ Postgres จริง (ถ้ามีในเครื่องทดสอบ)
pg = "/tmp/pgt"
if shutil.which("psql") and pathlib.Path(pg).exists() and subprocess.run(["psql", "-h", pg, "-p", "54329", "-U", "pguser", "-d", "postgres", "-Atc", "select 1"], capture_output=True).returncode == 0:
    subprocess.run(["psql", "-h", pg, "-p", "54329", "-U", "pguser", "-d", "postgres", "-qc", "drop database if exists tf_apply_test"]); subprocess.run(["psql", "-h", pg, "-p", "54329", "-U", "pguser", "-d", "postgres", "-qc", "create database tf_apply_test"])
    dbu = f"postgresql://pguser@/tf_apply_test?host={pg}&port=54329"; subprocess.run(["psql", dbu, "-qc", "do $$ begin create role anon nologin; exception when others then null; end $$; do $$ begin create role authenticated nologin; exception when others then null; end $$; do $$ begin create role service_role nologin bypassrls; exception when others then null; end $$; create publication supabase_realtime;"], capture_output=True)
    STATE["tables"] = False; r = tf("supabase-check", "--apply", env={**env, "DATABASE_URL": dbu})
    n = subprocess.run(["psql", dbu, "-Atc", "select count(*) from pg_tables where schemaname='public' and tablename like 'tf_%'"], capture_output=True, text=True).stdout.strip()
    ok("--apply สร้างตาราง tf_* บน Postgres จริงครบ 8 ตาราง", n == "8" and "สร้างตารางเรียบร้อย" in r.stdout, f"tables={n}")
    r = tf("supabase-check", "--apply", env={**env, "DATABASE_URL": dbu}); ok("--apply รันซ้ำได้ปลอดภัย", "สร้างตารางเรียบร้อย" in r.stdout)
else: print("SKIP --apply บน Postgres จริง (ไม่มี psql/Postgres ในเครื่องทดสอบ)")
# doctor + .env loader
r = tf("doctor"); ok("doctor: รันได้ แสดงรายการ ✓/!/✗ และสรุป", "สรุป:" in r.stdout and "แหล่ง tourkrub: โหลดได้" in r.stdout and "Python" in r.stdout, r.stdout.splitlines()[0] if r.stdout else r.stderr[:100])
(tmp / ".env").write_text('TF_TEST_A=hello\nTF_TEST_B="quoted value"  # comment\n# TF_TEST_C=ignored\n', "utf-8")
import importlib.util; spec = importlib.util.spec_from_file_location("tf", R / "tourfire.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.load_env(tmp / ".env")
ok(".env loader: อ่านค่า/ตัดเครื่องหมายคำพูด/ข้ามคอมเมนต์ และไม่ทับตัวแปรระบบ", os.environ.get("TF_TEST_A") == "hello" and os.environ.get("TF_TEST_B") == "quoted value" and "TF_TEST_C" not in os.environ)
print("TOTAL", len(res), "FAIL", res.count(False)); sys.exit(0 if all(res) else 1)
