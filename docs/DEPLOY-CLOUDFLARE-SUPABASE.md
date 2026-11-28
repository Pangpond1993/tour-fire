# ดีพลอย: Cloudflare Pages + Supabase (ทำเอง ~20 นาที)

```
 GitHub Actions (ทุก 20 นาที, Python)          Supabase (Postgres + Realtime)            Cloudflare Pages
 ingest/run_ingest.py ──ดึง 6 เว็บ──► เขียน ──► tf_snapshots / tf_programs / …  ◄──อ่าน── index.html + /api/deals (edge cache)
                                           └─► tf_live (แถวเล็ก) ──Realtime──► เบราว์เซอร์ผู้ใช้ รู้ทันทีว่ามีข้อมูลใหม่
        ▲ ปุ่ม "อัปเดต" ──► POST /api/refresh (Pages Function) ──► GitHub workflow_dispatch
```
**ทำไมไม่รันตัวดึงข้อมูลบน Cloudflare เอง:** ตัวดึงข้อมูลเป็น Python ที่ใช้เวลา 3–6 นาทีต่อรอบ (Workers จำกัดเวลา/ภาษา) จึงใช้ GitHub Actions (ฟรีสำหรับ repo สาธารณะ) หรือ cron บน VPS/Docker ที่รัน `python ingest/run_ingest.py` ได้เหมือนกัน

## ทางลัดด้วยคำสั่ง (แนะนำ)
คัดลอก `.env.example` เป็น `.env` แล้วกรอก `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_ANON_KEY` (และ `DATABASE_URL` ถ้าอยากให้สร้างตารางอัตโนมัติ) จากนั้น:
```bash
python tourfire.py doctor                 # ตรวจความพร้อม
python tourfire.py supabase-check --apply # สร้างตาราง (ถ้ามี DATABASE_URL + psql) หรือบอกให้วาง SQL ใน SQL Editor
python tourfire.py ingest                 # ดึงข้อมูลรอบแรกเข้า Supabase
python tourfire.py cloudflare-config      # เขียน cloudflare/public/config.js ให้เอง (ปฏิเสธ service_role key)
cd cloudflare && npx wrangler pages deploy public --project-name tour-fire
```
ขั้นตอนทำมือแบบละเอียดอยู่ด้านล่าง

## 1) Supabase (โปรเจกต์ใหม่ของคุณ)
1. สร้างโปรเจกต์ใหม่ (Dashboard → New project)
2. **SQL Editor** → วางไฟล์ `supabase/migrations/0001_tourfire.sql` ทั้งไฟล์ → Run (รันซ้ำได้ปลอดภัย)
3. **Project Settings → API** จดค่า: `Project URL`, `anon public key`, `service_role key` (ลับ! ห้ามใส่ในหน้าเว็บ)
4. ตรวจว่า Realtime เปิดตาราง `tf_live` แล้ว: Database → Replication → `supabase_realtime` ต้องมี `tf_live` (migration เพิ่มให้แล้ว)

## 2) GitHub (ตัวดึงข้อมูล)
1. อัปโหลดทั้งโปรเจกต์ขึ้น GitHub (แนะนำ repo **สาธารณะ** เพราะ Actions ฟรีไม่จำกัด; repo ส่วนตัวฟรี 2,000 นาที/เดือน ควรเปลี่ยน cron ใน `.github/workflows/ingest.yml` เป็นรายชั่วโมง)
2. Settings → Secrets and variables → Actions → เพิ่ม `SUPABASE_URL` และ `SUPABASE_SERVICE_KEY`
3. Actions → **ingest** → Run workflow (รอบแรก ~5–8 นาที) → ตรวจใน Supabase: `tf_live.version = 1` และ `tf_snapshots` มี 1 แถว
4. หลังจากนั้นรันเองทุก 20 นาที (GitHub อาจล่าช้าได้ ไม่ใช่เรียลไทม์ระดับวินาที)

## 3) Cloudflare Pages
1. แก้ `cloudflare/public/config.js` ใส่ `supabaseUrl` และ `supabaseAnonKey` (anon key เท่านั้น)
2. ดีพลอย (เลือก 1 วิธี) — **ต้องใช้วิธีที่รองรับ Functions** เพื่อให้ได้ edge cache และปุ่มอัปเดตจริง:
   - CLI: `cd cloudflare && npx wrangler pages deploy public --project-name tour-fire`
   - Git: Pages → Connect to Git → Root directory `cloudflare` → Build command ว่าง → Output `public`
   - (ทางลัด ไม่มี Functions: ลากโฟลเดอร์ `public` อัปโหลดใน Dashboard แล้วตั้ง `useProxy:false` ในไฟล์ config — ปุ่มอัปเดตจะเป็น "ตรวจข้อมูลใหม่" เท่านั้น)
3. Pages → Settings → Environment variables เพิ่ม `SUPABASE_URL`, `SUPABASE_ANON_KEY`
4. (ทางเลือก) เปิดปุ่ม "อัปเดต" ให้สั่งดึงข้อมูลจริง: สร้าง GitHub fine-grained token สิทธิ์ **Actions: Read and write** เฉพาะ repo นี้ → ตั้งเป็น Secret `GITHUB_TOKEN` + ตัวแปร `GITHUB_REPO=owner/repo` ใน Pages แล้วแก้ `config.js` เป็น `refresh: true`

## 4) ตรวจว่าใช้งานได้
- เปิดเว็บ → จุดสถานะมุมขวาบนต้องเป็น **LIVE** (เขียว) — ถ้าเป็น "ไม่สด" แปลว่า Realtime ต่อไม่ได้ (หน้าเว็บจะตรวจทุก 60 วินาทีแทน และบอกชัดเจน)
- แถบใต้ช่องค้นหาแสดง "ตรวจข้อมูลล่าสุด / เปลี่ยนแปลงล่าสุด" และกด "รายละเอียดการอัปเดต" ดูว่าเพิ่ม/หาย/ราคาลดเท่าไหร่
- ถ้าตัวดึงข้อมูลหยุด (>3 รอบ) จุดสถานะจะขึ้น "ข้อมูลเก่า ⚠"

## ปุ่ม Update ทำงานอย่างไร
| โหมด | สิ่งที่เกิดขึ้นเมื่อกด |
|---|---|
| เซิร์ฟเวอร์ Docker/VPS (`server.py`) | `POST /api/refresh` → ดึงใหม่ทันที (หน้ารายการสด, รายละเอียดอายุ ≤30 นาที) จำกัด 1 ครั้ง/2 นาที |
| Cloudflare + `refresh:true` | `POST /api/refresh` → GitHub Action → ดึงใหม่ → เขียน Supabase → Realtime แจ้งหน้าเว็บ (~3–8 นาที) ล็อก 5 นาที |
| Cloudflare + `refresh:false` | ตรวจว่ามีข้อมูลใหม่ในฐานข้อมูลหรือไม่ (ไม่สั่งดึง) |
| ไฟล์สแนปช็อต | ปุ่มปิด (ไม่มีเซิร์ฟเวอร์) |
เมื่อเสร็จ ระบบแจ้งสรุป เช่น "โปรแกรมใหม่ +3 · ราคาลด 2 · ไฟไหม้ใหม่ +8 · โปรแกรมที่หายไป −2" (นับเทียบรอบก่อนหน้า)

## ความปลอดภัย
- ผู้ใช้เว็บใช้ **anon key** เท่านั้น: RLS เปิดทุกตาราง อ่านได้อย่างเดียว (ทดสอบบน Postgres 16 จริง: anon insert/update/delete ถูกปฏิเสธ)
- `service_role key` อยู่ใน GitHub Secrets เท่านั้น · token สั่งดึงข้อมูลอยู่ในตัวแปรลับของ Pages Function
- `_headers` ตั้ง CSP/กัน iframe/nosniff · ข้อความจากเว็บต้นทางถูก escape ทุกจุดก่อนแสดง
- เฝ้าระวัง: โควตา egress ของ Supabase (ลดด้วย edge cache แยกตามเวอร์ชัน), โปรเจกต์ Free ถูก pause เมื่อไม่มีกิจกรรม 7 วัน (ตัวดึงข้อมูลทุก 20 นาทีช่วยให้ไม่ถูก pause)

## สถานะการทดสอบ (ตรงไปตรงมา)
| ส่วน | ทดสอบแล้ว | วิธี |
|---|---|---|
| `0001_tourfire.sql` | ✅ | รันบน Postgres 16 จริง 2 รอบ (idempotent); สิทธิ์ anon/service_role ตามที่ตั้งใจ |
| `supabase_sync.push` | ✅ | เซิร์ฟเวอร์ PostgREST จำลอง: 10 เงื่อนไข (ลำดับเขียน, heartbeat, สรุปนับถูก, ปิดโปรแกรมที่หาย ฯลฯ) |
| Pages Functions | ✅ ตรรกะ | จำลอง fetch/Cache API ด้วย Node: 11 เงื่อนไข — **ไม่ใช่ runtime Cloudflare จริง** |
| หน้าเว็บโหมด supabase + ปุ่ม Update | ✅ | เบราว์เซอร์จริง 19 เงื่อนไข โดยจำลอง REST/Realtime — **ยังไม่เคยต่อ Supabase จริง** |
| Supabase Realtime จริง, GitHub Actions, Cloudflare จริง | ❌ | ต้องใช้บัญชีของคุณ — ทำตามขั้นตอนด้านบนแล้วตรวจที่หัวข้อ 4 |
