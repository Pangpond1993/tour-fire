-- TOUR FIRE — Supabase schema (รันใน SQL Editor ของโปรเจกต์ Supabase ใหม่ของคุณ ครั้งเดียว; รันซ้ำได้ปลอดภัย)
-- หลักการ: ทุกตารางอ่านได้สาธารณะ (ข้อมูลทัวร์ไม่ใช่ข้อมูลส่วนบุคคล) · เขียนได้เฉพาะ service_role (ตัวดึงข้อมูลเท่านั้น)

-- 1) snapshot เต็ม (หน้าเว็บโหลดแถวล่าสุด) + แถวสถานะเล็กที่ Realtime ใช้แจ้ง "มีข้อมูลใหม่"
create table if not exists public.tf_snapshots (
  version int primary key,
  updated timestamptz not null default now(),
  payload jsonb not null
);
create table if not exists public.tf_live (
  id int primary key default 1 check (id = 1),
  version int not null default 0,
  updated timestamptz,
  running boolean not null default false,
  next_run timestamptz,
  status jsonb not null default '{}'::jsonb
);
insert into public.tf_live (id) values (1) on conflict (id) do nothing;

-- 2) ตารางวิเคราะห์ (ค่าปัจจุบัน + first_seen/last_seen/active; รายการที่หายไปถูกปิด active=false ไม่ลบ)
create table if not exists public.tf_programs (
  key text primary key, source text not null, source_id text not null, url text not null, title text,
  country text, region text, destination text, code text, days int, nights int, airline text,
  direct boolean, no_shop boolean, highlights text, hotels jsonb,
  first_seen timestamptz not null default now(), last_seen timestamptz not null default now(), active boolean not null default true
);
create table if not exists public.tf_departures (
  id text primary key, program_key text not null references public.tf_programs(key) on delete cascade,
  start date not null, "end" date, price int not null, price_old int, discount int, seat text, seats_left int,
  fire boolean, dup boolean, flags text, rank int,
  first_seen timestamptz not null default now(), last_seen timestamptz not null default now(), active boolean not null default true
);
create index if not exists ix_tf_dep_prog on public.tf_departures(program_key);
create index if not exists ix_tf_dep_start on public.tf_departures(start) where active;
create index if not exists ix_tf_prog_country on public.tf_programs(country) where active;

-- 3) ประวัติราคาจริง (บันทึกเฉพาะเมื่อราคาต่ำสุดของรอบเปลี่ยน หรือเห็นครั้งแรก) · เหตุการณ์ · ประวัติรอบดึง
create table if not exists public.tf_price_changes (
  id bigserial primary key, ts timestamptz not null default now(), key text not null, start date not null, price int not null, price_old int
);
create index if not exists ix_tf_pc on public.tf_price_changes(key, start, ts);
create table if not exists public.tf_events (
  id bigserial primary key, ts timestamptz not null default now(), type text, title text, country text, source text, start date, price int, was int, url text
);
create index if not exists ix_tf_events_ts on public.tf_events(ts desc);
create table if not exists public.tf_runs (
  id bigserial primary key, ts timestamptz not null default now(), version int, programs int, departures int, fire int, status jsonb, quality jsonb, summary jsonb
);
alter table public.tf_runs add column if not exists summary jsonb;   -- สรุปสิ่งที่เปลี่ยนในรอบนั้น (ใหม่/หาย/ราคาลด/…)

grant usage on schema public to anon, authenticated, service_role;
grant usage, select on all sequences in schema public to service_role;
-- 4) ความปลอดภัย: เปิด RLS ทุกตาราง, อ่านได้สาธารณะ, ไม่มีนโยบายเขียนสำหรับ anon/authenticated (service_role ข้าม RLS)
do $$
declare t text;
begin
  foreach t in array array['tf_snapshots','tf_live','tf_programs','tf_departures','tf_price_changes','tf_events','tf_runs'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists "public read" on public.%I', t);
    execute format('create policy "public read" on public.%I for select to anon, authenticated using (true)', t);
    execute format('revoke all on public.%I from anon, authenticated', t);
    execute format('grant select on public.%I to anon, authenticated', t);     -- อ่านอย่างเดียว (ระบุชัดเจน ไม่พึ่งค่าเริ่มต้นของโปรเจกต์)
    execute format('grant all on public.%I to service_role', t);
  end loop;
end $$;

-- 5) Realtime: เฉพาะแถวสถานะเล็ก (ไม่ส่ง payload ใหญ่ผ่าน WebSocket)
do $$
begin
  if not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime' and schemaname = 'public' and tablename = 'tf_live') then
    alter publication supabase_realtime add table public.tf_live;
  end if;
end $$;

-- 6) วิวสะดวกต่อการ query (security_invoker: ใช้สิทธิ์/RLS ของผู้เรียก)
create or replace view public.tf_fire_deals with (security_invoker = on) as
  select p.source, p.country, p.destination, p.title, p.url, d.start, d."end", d.price, d.price_old, d.discount, d.seat, d.seats_left, d.rank
  from public.tf_departures d join public.tf_programs p on p.key = d.program_key
  where d.active and p.active and d.fire and not coalesce(d.dup, false) and d.seat <> 'full';

grant select on public.tf_fire_deals to anon, authenticated;
grant all on public.tf_fire_deals to service_role;
