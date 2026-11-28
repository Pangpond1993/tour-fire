"""ฐานข้อมูลถาวร (SQLite — ใช้แค่ไลบรารีมาตรฐาน ย้ายไป Postgres ได้ ดู deploy/schema.postgres.sql)
ตาราง: runs (ประวัติรอบดึง) · programs/departures (ข้อมูลปัจจุบัน + first_seen/last_seen) · snapshots (payload ล่าสุด ใช้กู้คืนหลังรีสตาร์ท)
        price_changes (ประวัติราคาจริง บันทึกเมื่อเปลี่ยน) · events (ดีลใหม่/ราคาลด/หมด)"""
import gzip, hashlib, json, os, pathlib, sqlite3, time

DATA = pathlib.Path(os.environ.get("TF_DATA_DIR", pathlib.Path(__file__).parent))
DATA.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA / "tours.db"

SCHEMA = """
create table if not exists runs(id integer primary key autoincrement, ts text, version int, programs int, departures int, fire int, status_json text, quality_json text);
create table if not exists programs(key text primary key, source text, source_id text, url text, title text, country text, region text, destination text, code text, days int, nights int,
  airline text, direct int, no_shop int, highlights text, hotels_json text, first_seen text, last_seen text, active int default 1);
create table if not exists departures(id text primary key, program_key text, start text, end text, price int, price_old int, discount int, seat text, seats_left int, fire int, dup int,
  flags text, rank int, first_seen text, last_seen text, active int default 1);
create index if not exists ix_dep_prog on departures(program_key); create index if not exists ix_dep_start on departures(start);
create table if not exists snapshots(version int primary key, ts text, payload blob);
create table if not exists price_hist(ts text,key text,start text,price int);
create table if not exists price_changes(ts text,key text,start text,price int,price_old int);
create index if not exists ix_pc on price_changes(key,start,ts);
create table if not exists events(ts text,type text,title text,country text,source text,start text,price int,was int,url text);
"""

def connect():
    c = sqlite3.connect(DB_PATH, timeout=30); c.execute("pragma journal_mode=wal"); c.execute("pragma synchronous=normal"); c.executescript(SCHEMA); return c

def dep_id(key, d): return hashlib.sha1(f'{key}|{d["start"]}|{d["end"]}|{d["price"]}|{d["price_old"]}|{d["seat"]}|{d.get("seats_left")}'.encode()).hexdigest()[:20]

def save_run(state, now):
    """บันทึกผลการดึงรอบนี้: upsert ข้อมูลปัจจุบัน, ปิด (active=0) รายการที่หายไป, เก็บ snapshot และสรุปรอบ"""
    c = connect(); progs = state["programs"]
    c.execute("update programs set active=0"); c.execute("update departures set active=0")
    c.executemany("""insert into programs(key,source,source_id,url,title,country,region,destination,code,days,nights,airline,direct,no_shop,highlights,hotels_json,first_seen,last_seen,active)
      values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1) on conflict(key) do update set url=excluded.url,title=excluded.title,country=excluded.country,region=excluded.region,destination=excluded.destination,
      code=excluded.code,days=excluded.days,nights=excluded.nights,airline=excluded.airline,direct=excluded.direct,no_shop=excluded.no_shop,highlights=excluded.highlights,hotels_json=excluded.hotels_json,last_seen=excluded.last_seen,active=1""",
      [(p["key"], p["source"], p["id"], p["url"], p["title"], p["country"], p["region"], p["destination"], p.get("code"), p.get("days"), p.get("nights"), p.get("airline"), int(p["direct"]), int(p["no_shop"]),
        p.get("highlights"), json.dumps(p.get("hotels") or [], ensure_ascii=False), now, now) for p in progs])
    rows = [(dep_id(p["key"], d), p["key"], d["start"], d["end"], d["price"], d["price_old"], d["discount"], d["seat"], d.get("seats_left"), int(d["fire"]), int(bool(d.get("dup"))),
             ",".join(d.get("flags", [])), d.get("rank"), now, now) for p in progs for d in p["departures"]]
    c.executemany("""insert into departures(id,program_key,start,end,price,price_old,discount,seat,seats_left,fire,dup,flags,rank,first_seen,last_seen,active) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)
      on conflict(id) do update set discount=excluded.discount,fire=excluded.fire,dup=excluded.dup,flags=excluded.flags,rank=excluded.rank,last_seen=excluded.last_seen,active=1""", rows)
    payload = gzip.compress(json.dumps({k: state[k] for k in ("schema_version", "version", "updated", "programs", "status", "events", "runs", "matches", "quality", "update_log")}, ensure_ascii=False).encode(), 6)
    c.execute("insert or replace into snapshots values(?,?,?)", (state["version"], now, payload)); c.execute("delete from snapshots where version not in (select version from snapshots order by version desc limit 3)")
    c.execute("insert into runs(ts,version,programs,departures,fire,status_json,quality_json) values(?,?,?,?,?,?,?)",
              (now, state["version"], len(progs), len(rows), sum(1 for p in progs if p["is_fire"]), json.dumps(state["status"], ensure_ascii=False), json.dumps(state["quality"].get("normalize", {}))))
    c.commit(); c.close(); return len(rows)

def load_latest():
    try:
        c = connect(); r = c.execute("select payload from snapshots order by version desc limit 1").fetchone(); c.close()
        return json.loads(gzip.decompress(r[0])) if r else None
    except Exception: return None

def record_changes(progs, now):
    """ประวัติราคาต่อ (โปรแกรม, วันออกเดินทาง) = ราคาต่ำสุดของรอบนั้น (รอบเดียวกันอาจมีหลายตัวเลือกราคา เช่นคนละโรงแรม/เที่ยวบิน)
    บันทึกเมื่อเห็นครั้งแรกหรือเมื่อราคาต่ำสุดเปลี่ยนเท่านั้น เพื่อไม่ให้ตัวเลือกที่สลับลำดับกลายเป็น 'ราคาเปลี่ยน' ปลอม"""
    c = connect(); last = {}
    for k, s, p in c.execute("select key,start,price from price_changes where rowid in (select max(rowid) from price_changes group by key,start)"): last[(k, s)] = p
    cur = {}
    for p in progs:
        for d in p["departures"]:
            if d.get("dup"): continue
            k = (p["key"], d["start"])
            if k not in cur or d["price"] < cur[k][0]: cur[k] = (d["price"], d["price_old"])
    rows = [(now, k[0], k[1], v[0], v[1]) for k, v in cur.items() if last.get(k) != v[0]]
    c.executemany("insert into price_changes values(?,?,?,?,?)", rows); c.commit(); n = c.execute("select count(*) from price_changes").fetchone()[0]; c.close(); return len(rows), n

def add_events(ev):
    c = connect(); c.executemany("insert into events values(?,?,?,?,?,?,?,?,?)", [(e["ts"], e["type"], e["title"], e["country"], e["source"], e["start"], e["price"], e.get("was"), e["url"]) for e in ev]); c.commit(); c.close()

def history(key, start):
    c = connect(); r = c.execute("select ts,price,price_old from price_changes where key=? and start=? order by ts", (key, start)).fetchall(); c.close(); return r

def counts():
    c = connect(); o = {t: c.execute(f"select count(*) from {t}").fetchone()[0] for t in ("programs", "departures", "price_changes", "events", "runs", "snapshots")}; c.close(); return o
