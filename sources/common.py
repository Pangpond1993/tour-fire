"""ตัวช่วยกลางสำหรับตัวดึงข้อมูลทุกแหล่ง: ขอข้อมูลอย่างสุภาพ (หน่วงเวลา + แคช + ลองซ้ำ) และแปลงวันที่ไทย"""
import os, re, time, hashlib, pathlib, html as H, threading, urllib.request, urllib.error, urllib.parse
from datetime import date

CACHE = pathlib.Path(os.environ.get("TF_DATA_DIR", pathlib.Path(__file__).resolve().parent.parent)) / "cache"; CACHE.mkdir(parents=True, exist_ok=True)
LIST_TTL = int(os.environ.get("FIRE_LIST_TTL", 600))
DETAIL_TTL = int(os.environ.get("FIRE_DETAIL_TTL", 7200))
UA = "FireTourAggregator/0.1 (research prototype; polite crawler)"
TH_MON = {"ม.ค.":1,"ก.พ.":2,"มี.ค.":3,"เม.ย.":4,"พ.ค.":5,"มิ.ย.":6,"ก.ค.":7,"ส.ค.":8,"ก.ย.":9,"ต.ค.":10,"พ.ย.":11,"ธ.ค.":12}
_last = {}; _lk = threading.Lock()
_fail = {}   # โฮสต์ -> (จำนวนล้มเหลวติดกัน, เวลาที่ห้ามลองใหม่จนถึง) — เบรกวงจร: เว็บที่ค้าง/ตอบผิดปกติต่อเนื่องจะถูกข้าม ไม่ให้ลากทั้งรอบ
BREAK_AFTER = 6; BREAK_SECONDS = 300; TIMEOUT = int(os.environ.get("FIRE_HTTP_TIMEOUT", 25))

import ipaddress, socket
MAX_BYTES = int(os.environ.get("FIRE_MAX_BYTES", 20_000_000))
def assert_public_url(url):
    """กัน SSRF สำหรับลิงก์ที่ผู้ใช้วางเข้ามา: ต้องเป็น http/https และโฮสต์ต้องชี้ไปที่ IP สาธารณะเท่านั้น (ไม่ใช่ localhost/เครือข่ายภายใน/metadata ของคลาวด์)"""
    p = urllib.parse.urlparse(url)
    if os.environ.get("TF_ALLOW_PRIVATE_URLS") == "1" and p.scheme in ("http", "https", "file"): return True     # เฉพาะการทดสอบในเครื่องเท่านั้น — ห้ามตั้งบนเซิร์ฟเวอร์จริง
    if p.scheme not in ("http", "https") or not p.hostname: raise ValueError("ลิงก์ต้องขึ้นต้นด้วย http:// หรือ https://")
    if p.username or p.password: raise ValueError("ลิงก์ห้ามมีชื่อผู้ใช้/รหัสผ่านฝังอยู่")
    try: infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except socket.gaierror: raise ValueError("หาโฮสต์ของลิงก์ไม่พบ")
    for i in infos:
        ip = ipaddress.ip_address(i[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified: raise ValueError("ลิงก์ชี้ไปที่เครือข่ายภายใน/ที่อยู่ที่ไม่ใช่สาธารณะ — ไม่อนุญาต")
    return True

class _GuardRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        assert_public_url(newurl); return super().redirect_request(req, fp, code, msg, headers, newurl)     # รีไดเรกต์ไปเครือข่ายภายในก็ถูกกัน
_guard_opener = urllib.request.build_opener(_GuardRedirect)

def get(url, ttl=LIST_TTL, delay=0.6, data=None, headers=None, tag="", guard=False):
    """ดึง URL (GET, หรือ POST ถ้ามี data) พร้อมแคชบนดิสก์ และหน่วงเวลาต่อโฮสต์"""
    if guard: assert_public_url(url)
    key = hashlib.md5((url + (urllib.parse.urlencode(data) if data else "")).encode()).hexdigest()
    f = CACHE / f"{tag or urllib.parse.urlparse(url).netloc.split('.')[-2]}_{key}.html"
    if f.exists() and time.time() - f.stat().st_mtime < ttl: return f.read_text("utf-8")
    host = urllib.parse.urlparse(url).netloc
    n_fail, until = _fail.get(host, (0, 0))
    if n_fail >= BREAK_AFTER and time.time() < until: return f.read_text("utf-8") if f.exists() else ""    # เบรกวงจรเปิดอยู่: ไม่ยิงซ้ำ
    for i in range(2):
        with _lk:
            wait = delay - (time.time() - _last.get(host, 0)); _last[host] = time.time() + max(wait, 0)
        if wait > 0: time.sleep(wait)
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None,
                                         headers={"User-Agent": UA, "Accept-Language": "th,en;q=0.8", **(headers or {})})
            raw = (_guard_opener.open(req, timeout=TIMEOUT) if guard else urllib.request.urlopen(req, timeout=TIMEOUT)).read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES: raise ValueError("ไฟล์ใหญ่เกินกำหนด")
            t = raw.decode("utf-8", "ignore"); f.write_text(t, "utf-8"); _fail[host] = (0, 0); return t
        except urllib.error.HTTPError as e:
            _fail[host] = (_fail.get(host, (0, 0))[0] + 1, time.time() + BREAK_SECONDS)
            if 400 <= e.code < 500 and e.code not in (408, 429): break      # 404/403 ฯลฯ: ลองซ้ำไม่ช่วย (ไม่เสียเวลา)
            time.sleep(2 * (i + 1))
        except Exception: _fail[host] = (_fail.get(host, (0, 0))[0] + 1, time.time() + BREAK_SECONDS); time.sleep(2 * (i + 1))
    return f.read_text("utf-8") if f.exists() else ""   # ล้มเหลว: ใช้แคชเก่าดีกว่าไม่มีข้อมูล

def piped(h):
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "", h, flags=re.S)
    t = H.unescape(re.sub(r"<[^>]+>", "|", t)); t = re.sub(r"\s+", " ", t)
    return re.sub(r"(\| ?)+", "|", t)

def txt(s): return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<!--.*?-->", "", s)))).strip()
def num(s): return int(re.sub(r"[^\d]", "", s))

def th_date(d, mon, yy):
    """'28','พ.ย.','69' (พ.ศ. 2 หลัก) หรือ 2569 -> date"""
    y = int(yy); y = y + 2500 - 543 if y < 100 else y - 543 if y > 2400 else y
    return date(y, TH_MON[mon], int(d))

def infer_year(day, mon, ref=None):
    ref = ref or date.today()
    for y in (ref.year, ref.year + 1):
        try:
            d = date(y, mon, day)
        except ValueError: continue
        if (d - ref).days >= -5: return d
    return date(ref.year + 1, mon, day)

def seat_class(n):
    return "full" if n <= 0 else "almost_full" if n <= 3 else "low" if n <= 9 else "available"

# ---------------------------------------------------------------- robots.txt (ใช้ในแหล่งใหม่/แม่แบบ — แหล่งเดิมตรวจด้วยมือแล้ว)
import urllib.robotparser
_robots = {}
def robots_allowed(url, agent="FireTourAggregator"):
    """True ถ้า robots.txt ของโฮสต์อนุญาตให้เก็บ URL นี้ (ดึง robots.txt ไม่ได้ = ถือว่าไม่ได้ห้าม แต่คืน None เพื่อให้ผู้เรียกแจ้งเตือน)"""
    p = urllib.parse.urlparse(url)
    if p.scheme in ("file", ""): return True
    rp = _robots.get(p.netloc)
    if rp is None:
        rp = urllib.robotparser.RobotFileParser(); rp.set_url(f"{p.scheme}://{p.netloc}/robots.txt")
        try:
            req = urllib.request.Request(rp.url, headers={"User-Agent": UA}); rp.parse(urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore").splitlines())
        except Exception: rp = False
        _robots[p.netloc] = rp
    if rp is False: return None
    return rp.can_fetch(agent, url)


_IMG_BAD = ("logo", "favicon", "placeholder", "default", "country-image", "/gen/", "no-image", "noimage", "blank")
def og_image(html):
    """รูปปกของโปรแกรมจากหน้ารายละเอียด (og:image) — คืน URL https เท่านั้น; ไม่ใช่รูปโลโก้/รูปประเทศทั่วไป/ค่าเริ่มต้น; ไม่พบ = None (ไม่เดา ไม่แต่ง)"""
    import html as _h
    m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]*content=["\']([^"\']+)', html) or re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*property=["\']og:image["\']', html)
    if not m: return None
    u = _h.unescape(m.group(1)).strip()
    if not u.startswith("https://") or len(u) > 500 or any(b in u.lower() for b in _IMG_BAD): return None
    return u

def thumb_url(u):
    """ตัวย่อรูปสำหรับรายการ เฉพาะโฮสต์ที่ปรับขนาดได้จริง (ทดสอบแล้ว): Next Trip (Cloudflare Images) และ Tourwow; ที่อื่นคืน None (ไม่ย่อ → ไม่แสดงในรายการ เพื่อไม่ให้โหลดหนัก) ยกเว้นไฟล์เล็กอยู่แล้ว"""
    if not u: return None
    if "imagedelivery.net" in u and u.endswith("/public"): return u[:-len("public")] + "w=480,q=60,f=auto"
    if "tourwow-pools-for-chatbot.vercel.app/api/v3/img" in u: return u + ("&" if "?" in u else "?") + "w=480"
    if "travelzeed.com/images/tour/" in u: return u        # ~150 KB
    return None
