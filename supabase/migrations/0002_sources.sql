-- TOUR FIRE — ตารางแหล่งข้อมูลที่ผู้ดูแลวางลิงก์เข้ามา (ระบบตรวจจับ/อัปเดตให้เอง)  รันต่อจาก 0001 (รันซ้ำได้ปลอดภัย)
create table if not exists public.tf_sources (
  id text primary key,                                   -- slug สร้างจากชื่อ/โฮสต์
  url text not null check (url ~ '^https?://' and length(url) <= 600),
  name text,
  kind text,                                             -- csv | json | auto_html
  status text not null default 'pending' check (status in ('pending', 'active', 'needs_review', 'failed')),
  enabled boolean not null default true,
  config jsonb,                                          -- ค่าตั้งค่าที่ตรวจจับได้ (ใช้ดึงข้อมูลทุกรอบ)
  report jsonb,                                          -- ผลตรวจล่าสุด: จำนวนโปรแกรม/รอบ/ที่ถูกกัน/ความครบ/เหตุผล/ตัวอย่าง
  last_check_at timestamptz, last_ok_at timestamptz, last_error text,
  added_at timestamptz not null default now(), note text
);
create index if not exists ix_tf_sources_status on public.tf_sources(status) where enabled;
alter table public.tf_sources enable row level security;
drop policy if exists "public read" on public.tf_sources;
create policy "public read" on public.tf_sources for select to anon, authenticated using (true);
revoke all on public.tf_sources from anon, authenticated;
grant select on public.tf_sources to anon, authenticated;
grant all on public.tf_sources to service_role;
