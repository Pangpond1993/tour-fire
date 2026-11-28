"""ทดสอบการดึงรูปโปรแกรม: og_image (กรองโลโก้/รูปประเทศ/ไม่ใช่ https), thumb_url, และ parser ของแต่ละเว็บ (บนหน้าที่แคชไว้จริงถ้ามี)"""
import glob, os, sys
sys.path.insert(0, "."); from sources import common as C
res = []
def ok(n, c, x=""): res.append(c); print(("PASS " if c else "FAIL ") + n + (f"  — {x}" if x else ""))
og = lambda u: f'<html><head><meta property="og:image" content="{u}"/></head></html>'
ok("รับรูป https ปกติ", C.og_image(og("https://cdn.example.com/a/b.jpg")) == "https://cdn.example.com/a/b.jpg")
ok("แปลง &amp; กลับเป็น &", C.og_image(og("https://cdn.example.com/a.jpg?w=1&amp;h=2")) == "https://cdn.example.com/a.jpg?w=1&h=2")
ok("ปฏิเสธ http (ไม่ใช่ https)", C.og_image(og("http://cdn.example.com/a.jpg")) is None)
ok("ปฏิเสธโลโก้", C.og_image(og("https://www.etravelway.com/images/gen/etravelway.fire_logo.webp")) is None and C.og_image(og("https://tourwow.com/tw/logo.png")) is None)
ok("ปฏิเสธรูปประเทศทั่วไป (ไม่ใช่รูปของโปรแกรมนั้น)", C.og_image(og("https://image.mushroomtravel.com/x/country-image/taiwan.png")) is None)
ok("ไม่มี og:image → None (ไม่เดา)", C.og_image("<html></html>") is None)
ok("รองรับลำดับ attribute กลับด้าน", C.og_image('<meta content="https://x.example.com/p.jpg" property="og:image">') == "https://x.example.com/p.jpg")
ok("thumb: Next Trip ย่อได้", C.thumb_url("https://imagedelivery.net/ABC/tour-cover-1/public") == "https://imagedelivery.net/ABC/tour-cover-1/w=480,q=60,f=auto")
ok("thumb: Tourwow เติม w=480", C.thumb_url("https://tourwow-pools-for-chatbot.vercel.app/api/v3/img?id=7") .endswith("id=7&w=480"))
ok("thumb: Tourkrub ไม่มี (CDN ไม่ย่อ ไฟล์หลาย MB)", C.thumb_url("https://cdn.tourkrub.co/tours/1/cover_picture/a.jpg?width=1200") is None)
n = 0; bad = 0
for f in glob.glob("cache/*.html")[:900]:
    u = C.og_image(open(f, encoding="utf-8", errors="ignore").read())
    if u: n += 1; bad += (not u.startswith("https://") or "logo" in u.lower())
ok("บนหน้าแคชจริง: พบรูป >100 หน้า และไม่มีรูปที่ไม่ผ่านเกณฑ์หลุดมา", n > 100 and bad == 0, f"found={n} bad={bad}") if glob.glob("cache/*.html") else ok("ข้ามการทดสอบบนหน้าแคชจริง (ไม่มีแคช)", True)
import pipeline
p = pipeline.normalize([{"source": "T", "id": "1", "url": "https://x.example/1", "title": "ทัวร์ญี่ปุ่น", "country_th": "ญี่ปุ่น", "image": "https://imagedelivery.net/A/c/public", "departures": [{"start": "2099-12-01", "end": "2099-12-05", "adult": 9000, "seat": "available"}]}], __import__("datetime").date.today())[0]
ok("pipeline ส่งผ่าน image + สร้าง thumb", p and p[0]["image"].endswith("/public") and p[0]["thumb"].endswith("w=480,q=60,f=auto"), str(p[0].get("thumb")) if p else "no")
p2 = pipeline.normalize([{"source": "T", "id": "2", "url": "https://x.example/2", "title": "ทัวร์", "country_th": "ญี่ปุ่น", "image": "http://insecure.example/a.jpg", "departures": [{"start": "2099-12-01", "end": "2099-12-05", "adult": 9000, "seat": "available"}]}], __import__("datetime").date.today())[0]
ok("pipeline ทิ้งรูปที่ไม่ใช่ https", p2[0]["image"] is None and p2[0]["thumb"] is None)
print("TOTAL", len(res), "FAIL", res.count(False)); sys.exit(0 if all(res) else 1)
