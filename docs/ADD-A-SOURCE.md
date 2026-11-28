# เพิ่ม / แก้ไข / ปิด แหล่งข้อมูลทีหลัง

หลักการ: **เพิ่มแหล่งใหม่ได้โดยไม่แก้โค้ดหลักและไม่แก้หน้าเว็บ** — แหล่งใหม่จะเข้าตัวกรอง การจัดอันดับ การจับคู่ข้ามเว็บ ปฏิทิน และหน้า "แหล่งข้อมูล" เองอัตโนมัติ
ทุกแหล่ง (เดิมและใหม่) ผ่านตัวตรวจ `sources/validate.py` ก่อนเข้าระบบ: ข้อมูลที่ขาดสิ่งจำเป็นหรือเป็นไปไม่ได้ถูก **กัน พร้อมรายงานเหตุผลที่หน้า "แหล่งข้อมูล"** ไม่ถูกแก้และไม่หายเงียบ ๆ

## ทางที่ 0 — วางลิงก์ (ง่ายสุด)
ให้ระบบตรวจจับและดึงให้เอง: หน้า `#admin` บน Cloudflare, หรือ `python tourfire.py add-url "https://…"` — ดูคู่มือละเอียดที่ [GUIDE-DEPLOY-AND-ADD-SOURCES-TH.md](GUIDE-DEPLOY-AND-ADD-SOURCES-TH.md) (มีสถานะ active/รออนุมัติ/ใช้ไม่ได้ และข้อจำกัดของตัวอ่านหน้าเว็บทั่วไป)

## ทางที่ 1 — ฟีด CSV / JSON / Google Sheet (ไม่ต้องเขียนโค้ด)
เหมาะกับข้อมูลที่คุณหรือพาร์ตเนอร์ (เอเจนซี่) ส่งให้เอง เช่น Google Sheet ที่เผยแพร่เป็น CSV, API ภายใน, ไฟล์ JSON
1. เปิด `sources.json` เพิ่มรายการใน `"feeds"`:
```json
{ "id": "agency_sheet", "name": "ชื่อที่แสดง", "kind": "csv",
  "url": "https://docs.google.com/spreadsheets/d/e/XXXX/pub?output=csv",
  "site": "https://เว็บของเอเจนซี่", "coverage": "ข้อมูลจากชีตของเอเจนซี่ XYZ อัปเดตทุกวัน",
  "ignore_robots": true,
  "fields": { "id": "program_id", "title": "title", "url": "link", "country": "country", "destination": "city",
              "days": "days", "nights": "nights", "airline": "airline", "direct": "direct", "no_shop": "no_shop",
              "start": "depart", "end": "return", "price": "price", "price_old": "normal_price",
              "seats": "seats_left", "status": "status" } }
```
2. ทดลอง: `python tourfire.py check agency_sheet` — ดึง 1 รอบ แสดงว่าโปรแกรม/รอบผ่านกี่รายการ ถูกกันเพราะอะไร และเว็บให้ข้อมูลครบแค่ไหน (สายการบิน ที่นั่ง ราคาเดิม ฯลฯ)
3. ผ่านแล้วบันทึก — ฟีดใน `feeds` เปิดอยู่แล้วโดยปริยาย (ปิดด้วย `python tourfire.py disable agency_sheet` หรือ `"enabled": false`) รีสตาร์ทเซิร์ฟเวอร์ หรือรอรอบ GitHub Actions ถัดไป

| ฟิลด์ใน `fields` | ความหมาย | จำเป็น |
|---|---|---|
| `id`, `title`, `url` | รหัสโปรแกรม (คอลัมน์เดียวกันหลายแถว = โปรแกรมเดียวกัน) · ชื่อ · ลิงก์ http/https | ✅ (title หรือ code อย่างใดอย่างหนึ่ง) |
| `start`, `end`, `price` | วันออกเดินทาง · วันกลับ · ราคาผู้ใหญ่ (บาท) | ✅ |
| `country` `destination` `days` `nights` `airline` `direct` `no_shop` `highlights` `hotels`(คั่นด้วย \|) `code` | ข้อมูลโปรแกรม | ไม่บังคับ |
| `price_old`, `seats`, `status`, `fire`, `child` | ราคาเดิม · จำนวนที่นั่ง · สถานะ (ว่าง/เหลือน้อย/ใกล้เต็ม/เต็ม) · ธงไฟไหม้ · ราคาเด็ก | ไม่บังคับ |

ตัวเลือกอื่น: `date_format` (`auto` รับ ISO, วัน/เดือน/ปี, และปี พ.ศ. หรือระบุ pattern เช่น `%d/%m/%Y`) · `seat_status_map` (แปลงคำสถานะของคุณ) · `price_multiplier` · `derive_end_from_days` (ถ้าไม่มีวันกลับ ให้คำนวณจากจำนวนวัน — เปิดเองเท่านั้น ระบบไม่เดาให้) · `url_template` (`https://.../{id}`) · `ttl` (อายุแคชวินาที)
**JSON:** ใส่ `"kind": "json"` และ `"records_path": "data.items"` ชื่อฟิลด์ใช้ dot-path ได้ (`dest.country`) ถ้าแต่ละโปรแกรมมีรอบซ้อนอยู่ข้างใน ใส่ `"departures_path": "rounds"` และ `"dep_fields": {...}` (ตัวอย่างจริงที่ทดสอบ: `tests/fixtures/partner.json`, `tests/fixtures/agency.csv`)
`ignore_robots`: ตั้ง `true` เฉพาะข้อมูลที่คุณเป็นเจ้าของ/ได้รับอนุญาต (เช่นชีตของคุณเอง) — ฟีดจากเว็บสาธารณะอื่นปล่อยเป็นค่าเริ่มต้น ระบบจะเคารพ robots.txt

## ทางที่ 2 — โมดูล Python (เว็บที่ต้องอ่านจาก HTML/API)
```bash
python tourfire.py new-source my_site --name "My Site" --site https://my-site.example   # สร้าง sources/my_site.py (แม่แบบพร้อมคำอธิบาย)
# เขียน fetch() ให้คืนรายการโปรแกรม (ดู sources/tourwow.py เป็นตัวอย่างจริง)
python tourfire.py check my_site       # ทดลอง + ตรวจรูปแบบ + ความครบของข้อมูล
python tourfire.py enable my_site      # เปิดใช้ (เพิ่มลง sources.json)
```
รูปแบบที่ `fetch()` ต้องคืน (ต่อโปรแกรม): `id`, `url`, `title`, `source` (= `META["name"]`), `country_th`, `days`, `nights`, `airline`, `direct`, `no_shop`, `highlights`, `departures[]` แต่ละรอบ: `start`, `end` (YYYY-MM-DD), `adult`, `adult_old`, `seat` (`available|low|almost_full|full`), `seats_left`, `fire`
ใช้ `C.get(url, ttl=..., tag=...)` จาก `sources/common.py` เสมอ — ได้การหน่วงเวลาต่อโฮสต์ แคช ลองซ้ำ และเบรกวงจร (เว็บที่ค้างไม่ลากทั้งรอบ) · `C.robots_allowed(url)` ตรวจ robots.txt
`META` (id, name, site, coverage) ถูกส่งไปแสดงในหน้า "แหล่งข้อมูล" เอง

## เช็กลิสต์ก่อนเปิดแหล่งใหม่ (ทั้งสองทาง)
1. **สิทธิ์:** robots.txt อนุญาต · อ่านข้อกำหนดการใช้งานของเว็บ · เว็บที่ใช้ระบบกันบอท (Cloudflare challenge) ไม่ควรหลบ ให้ขอข้อมูลจากเจ้าของแทน · Facebook/IG/TikTok/LINE ไม่ดึง
2. `python tourfire.py check <id>` ต้องขึ้น "ผ่าน" (โปรแกรมที่ถูกกัน ≤ 20%) และตรวจตัวอย่างที่แสดงด้วยตา เทียบกับหน้าเว็บต้นทาง 2–3 รายการ
3. ชื่อ `META["name"]` ต้องไม่ซ้ำกับแหล่งอื่น (ใช้เป็นตัวกรอง/ป้ายแหล่งที่มา)
4. ประเทศที่ไม่รู้จัก: ถ้าระบบจัดกลุ่มไม่ถูก (เช่นสะกดต่าง) เพิ่มใน `sources.json` → `"country_aliases": {"ชื่อที่เว็บใช้": "ชื่อมาตรฐาน"}`
5. หลังเปิด ดูหน้า "แหล่งข้อมูล" ในเว็บ: จำนวน ความครบของข้อมูล และกล่อง "ข้อมูลไม่ผ่านตรวจ" (ถ้ามี)

## แก้ไข / ปิด / ถอดแหล่ง
- ปิดชั่วคราว: `python tourfire.py disable <id>` (ข้อมูลเดิมของแหล่งนั้นจะหายไปจากรอบถัดไป) · เปิดกลับ `enable`
- เว็บเปลี่ยนโครงสร้างจนดึงไม่ได้: หน้า "แหล่งข้อมูล" ขึ้นสถานะ "ใช้ข้อมูลรอบก่อน" (ระบบใช้ข้อมูลเดิมของแหล่งนั้นต่อ ไม่ให้หายทั้งชุด) → แก้ตัวดึงข้อมูล แล้ว `check` ใหม่
- แหล่งที่ตัดสินใจไม่ทำ ให้ใส่ใน `"excluded"` พร้อมเหตุผล — แสดงในหน้า "แหล่งข้อมูล" เพื่อให้ผู้ใช้เห็นว่าอะไรยังไม่ครอบคลุม
- ชื่อแหล่งต้องคงที่ถ้าไม่ต้องการให้รายการโปรดเก่าหาย (key ของโปรแกรม = `ชื่อแหล่ง:รหัส`)
