"""อ่าน/เขียน sources.json (แก้ด้วยคำสั่ง ไม่ต้องเปิดไฟล์เอง)"""
import json, os, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
def path(): return pathlib.Path(os.environ.get("TF_SOURCES_CONFIG", ROOT / "sources.json"))
def load():
    try: return json.loads(path().read_text("utf-8"))
    except FileNotFoundError: return {"enabled": [], "feeds": [], "excluded": []}
def save(c): path().write_text(json.dumps(c, ensure_ascii=False, indent=2) + "\n", "utf-8")
def module_ids():
    return sorted(p.stem for p in (ROOT / "sources").glob("*.py") if p.stem not in ("common", "validate", "feed") and not p.stem.startswith("_"))
def set_enabled(sid, on):
    c = load(); feeds = {f["id"]: f for f in c.get("feeds", [])}
    if sid in feeds: feeds[sid]["enabled"] = on
    elif sid in module_ids():
        en = [x for x in c.get("enabled", []) if x != sid]
        if on: en.append(sid)
        c["enabled"] = en
    else: raise SystemExit(f"ไม่พบแหล่ง '{sid}' (มีโมดูล: {', '.join(module_ids()) or '-'} · ฟีด: {', '.join(feeds) or '-'})")
    save(c); return c
