# Cloudflare Pages — TOUR FIRE
1. แก้ `public/config.js` (supabaseUrl, supabaseAnonKey [, refresh])
2. `cd cloudflare && npx wrangler pages deploy public --project-name tour-fire`  (ต้องใช้ wrangler/Git เพื่อให้ `functions/` ทำงาน)
3. Pages → Settings → Environment variables: `SUPABASE_URL`, `SUPABASE_ANON_KEY` (+ `GITHUB_TOKEN`, `GITHUB_REPO` ถ้าเปิดปุ่มอัปเดตจริง)
รายละเอียดครบ: ../docs/DEPLOY-CLOUDFLARE-SUPABASE.md
```
public/      index.html (สร้างโดย build.py) · config.js · _headers
functions/   api/deals.js (edge cache snapshot) · api/refresh.js (ปุ่มอัปเดต → GitHub Actions)
```
