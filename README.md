# TOUR FIRE
รวมรอบเดินทางทัวร์ที่ใกล้ออกเดินทางและราคาลดจากหลายเว็บ — เทียบข้ามเว็บ ตรวจที่มา อัปเดตอัตโนมัติ มีฐานข้อมูล เพิ่มแหล่งข้อมูลทีหลังได้

## เริ่มใช้งาน (เครื่องเดียว ไม่ต้องติดตั้งอะไรเพิ่ม — Python 3.10+)
```bash
python tourfire.py doctor     # ตรวจความพร้อม
python tourfire.py start      # สร้างหน้าเว็บ + รันเซิร์ฟเวอร์ → http://localhost:8000
```
รอบดึงข้อมูลแรก ~3–6 นาที หลังจากนั้นอัปเดตเองทุก 10 นาที (ปรับด้วย `REFRESH_INTERVAL`) และกดปุ่ม "อัปเดต" บนเว็บเพื่อดึงทันทีได้

## เพิ่ม/เปิด/ปิดแหล่งข้อมูล — ไม่ต้องแก้หน้าเว็บ
```bash
python tourfire.py sources                       # ดูแหล่งทั้งหมด
python tourfire.py new-source my_site --name "My Site" --site https://...   # สร้างแม่แบบโมดูล
python tourfire.py check my_site                 # ทดลองดึง + ตรวจรูปแบบ + ความครบของข้อมูล
python tourfire.py enable my_site                # เปิดใช้   (disable = ปิด)
```
หรือเพิ่มจาก CSV/JSON/Google Sheet โดยไม่เขียนโค้ด: ตั้งค่าใน `sources.json` → ดู [docs/ADD-A-SOURCE.md](docs/ADD-A-SOURCE.md)

## ขึ้นเว็บจริง
| วิธี | คำสั่ง |
|---|---|
| Docker / VPS / Fly.io / Render | `docker compose up -d --build` (ดู [docs/INSTALL-AND-USE.md](docs/INSTALL-AND-USE.md)) |
| Cloudflare Pages + Supabase | [docs/DEPLOY-CLOUDFLARE-SUPABASE.md](docs/DEPLOY-CLOUDFLARE-SUPABASE.md) — คัดลอก `.env.example` เป็น `.env` แล้ว `python tourfire.py supabase-check --apply` · `python tourfire.py cloudflare-config` · `python tourfire.py ingest` |

ไฟล์เดี่ยวเปิดดูทันที (สแนปช็อต): `dist/tour-fire.html` · เอกสารทั้งหมด: [docs/README.md](docs/README.md) · ทดสอบ: `python tourfire.py test`
