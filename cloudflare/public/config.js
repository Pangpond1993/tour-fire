// ตั้งค่าก่อนอัปโหลด (แก้ 2 บรรทัดแรก): Supabase → Project Settings → API
// anon key เปิดเผยในหน้าเว็บได้ตามออกแบบ (RLS อนุญาตอ่านอย่างเดียว) ห้ามใส่ service_role key ที่นี่เด็ดขาด
window.TF_CONFIG = {
  supabaseUrl: "https://YOUR-PROJECT-REF.supabase.co",
  supabaseAnonKey: "YOUR_SUPABASE_ANON_KEY",
  refresh: false,  // true = ปุ่ม "อัปเดต" สั่งดึงข้อมูลจริงผ่าน /api/refresh (ต้องตั้ง GITHUB_TOKEN + GITHUB_REPO ตาม README) · false = ปุ่มจะ "ตรวจข้อมูลใหม่" เท่านั้น
  useProxy: true   // true = โหลด snapshot ผ่าน /api/deals (Cloudflare Pages Function + edge cache)  false = อ่านตรงจาก Supabase
};
