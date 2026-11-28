"""สร้างแม่แบบโมดูลแหล่งข้อมูลใหม่: python tourfire.py new-source <id> --name "ชื่อ" --site https://..."""
import pathlib, re
TEMPLATE = '''"""{name} — แหล่งข้อมูลใหม่ (สร้างจาก tourfire.py new-source)
ขั้นตอน: 1) ตรวจ robots.txt/ข้อกำหนดของเว็บ  2) เขียนตัวแยกข้อมูลใน fetch()  3) python tourfire.py check {id}  4) python tourfire.py enable {id}
ดูรูปแบบข้อมูลที่ต้องคืนและตัวอย่างเต็มใน docs/ADD-A-SOURCE.md (หรือดู sources/tourwow.py เป็นตัวอย่างจริง)"""
from . import common as C

META = {{"id": "{id}", "name": "{name}", "site": "{site}", "kind": "scraper",
        "coverage": "อธิบายว่าแหล่งนี้ครอบคลุมอะไร และข้อจำกัด (ข้อความนี้แสดงในหน้า 'แหล่งข้อมูล')"}}

LIST_URL = "{site}"          # TODO: URL หน้ารายการโปรแกรม


def fetch():
    """คืนรายการโปรแกรม (list[dict]) รูปแบบเดียวกับทุกแหล่ง — ห้ามแก้/เดาค่า ถ้าเว็บไม่ระบุให้ปล่อยว่าง
    โปรแกรม = {{"id", "url", "title", "source": META["name"], "country_th": "ญี่ปุ่น", "days", "nights", "airline", "direct", "no_shop", "highlights",
               "departures": [{{"start": "2026-12-10", "end": "2026-12-14", "adult": 25900, "adult_old": 39900, "seat": "available|low|almost_full|full", "seats_left": 3, "fire": False}}]}}"""
    programs = []
    # if C.robots_allowed(LIST_URL) is False: raise RuntimeError("robots.txt ไม่อนุญาต")      # 1) ตรวจ robots ก่อนเสมอ
    # html = C.get(LIST_URL, ttl=C.LIST_TTL, tag=META["id"])                                  # 2) ดึงหน้า (มีหน่วงเวลา/แคช/ลองซ้ำให้แล้ว)
    # for card in parse_cards(html):                                                           # 3) แยกข้อมูลของคุณเอง
    #     programs.append({{...}})
    return programs


if __name__ == "__main__":
    import json
    r = fetch(); print(len(r), "programs"); print(json.dumps(r[:1], ensure_ascii=False, indent=1))
'''
def create(sid, name, site, out):
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,30}", sid): raise SystemExit("id ต้องเป็นตัวพิมพ์เล็ก a-z 0-9 _ (ขึ้นต้นด้วยตัวอักษร ยาว 2–31)")
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); f = out / f"{sid}.py"
    if f.exists(): raise SystemExit(f"มีไฟล์ {f} อยู่แล้ว ไม่เขียนทับ")
    f.write_text(TEMPLATE.format(id=sid, name=name or sid, site=site or "https://example.com"), "utf-8"); return f
