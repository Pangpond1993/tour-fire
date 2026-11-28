-- Postgres / Supabase schema (เทียบเท่า store.py SQLite) — แยกสคีมา tourfire ไม่ปนกับตารางอื่น
create schema if not exists tourfire;
create table if not exists tourfire.programs(key text primary key, source text not null, source_id text not null, url text not null, title text, country text, region text, destination text, code text,
  days int, nights int, airline text, direct boolean, no_shop boolean, highlights text, hotels jsonb, first_seen timestamptz, last_seen timestamptz, active boolean default true);
create table if not exists tourfire.departures(id text primary key, program_key text references tourfire.programs(key) on delete cascade, start date not null, "end" date, price int not null, price_old int,
  discount int, seat text, seats_left int, fire boolean, dup boolean, flags text, rank int, first_seen timestamptz, last_seen timestamptz, active boolean default true);
create index if not exists ix_dep_prog on tourfire.departures(program_key); create index if not exists ix_dep_start on tourfire.departures(start);
create table if not exists tourfire.price_changes(ts timestamptz not null, key text not null, start date not null, price int not null, price_old int);
create index if not exists ix_pc on tourfire.price_changes(key,start,ts);
create table if not exists tourfire.events(ts timestamptz, type text, title text, country text, source text, start date, price int, was int, url text);
create table if not exists tourfire.runs(id bigserial primary key, ts timestamptz default now(), version int, programs int, departures int, fire int, status jsonb);
-- แถวเดียวที่ไคลเอนต์ subscribe Realtime (เล็ก) แล้วค่อยดึงข้อมูลเต็ม
create table if not exists tourfire.live(id int primary key default 1, version int, updated timestamptz, running boolean default false);
