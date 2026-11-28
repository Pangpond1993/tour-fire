// anon/publishable key เปิดเผยได้ (อ่านอย่างเดียวด้วย RLS) ห้ามใส่ secret/service_role key
window.TF_CONFIG = {
  supabaseUrl: "https://wylcdlesklsbzuhgwvux.supabase.co",
  supabaseAnonKey: "sb_publishable_OSdI2d7gXVDvjqgNshStnw__42VmBoV",
  refresh: false,   // เปลี่ยนเป็น true เมื่อตั้ง GITHUB_TOKEN + GITHUB_REPO ใน Cloudflare แล้ว
  useProxy: false   // เปลี่ยนเป็น true เมื่อตั้ง SUPABASE_URL + SUPABASE_ANON_KEY ใน Cloudflare แล้ว
};
