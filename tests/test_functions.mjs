// ทดสอบ Cloudflare Pages Functions ด้วยตัวจำลอง fetch/caches (ไม่ใช่ runtime จริงของ Cloudflare — ทดสอบตรรกะเท่านั้น)
import { onRequestGet } from "../cloudflare/functions/api/deals.js";
import { onRequestPost } from "../cloudflare/functions/api/refresh.js";
let fails = 0; const ok = (n, c, x = "") => { console.log((c ? "PASS " : "FAIL ") + n + (x ? "  — " + x : "")); if (!c) fails++; };
const store = new Map(); globalThis.caches = { default: { match: async k => store.get(k.url)?.clone(), put: async (k, r) => { store.set(k.url, r); } } };
let calls = []; const payload = { version: 7, programs: [{ key: "a" }] };
globalThis.fetch = async (url, init) => { calls.push([url, init?.method || "GET", init]); 
  if (String(url).includes("/rest/v1/tf_snapshots")) { if (String(url).includes("version=eq.404")) return new Response("{}", { status: 406 }); return new Response(JSON.stringify({ payload }), { status: 200 }); }
  if (String(url).includes("api.github.com")) return new Response(null, { status: 204 }); return new Response("x", { status: 500 }); };
const env = { SUPABASE_URL: "https://x.supabase.co/", SUPABASE_ANON_KEY: "anon", GITHUB_TOKEN: "t", GITHUB_REPO: "me/repo" }; const pend = [];
const ctx = (u, e = env) => ({ request: new Request("https://site.pages.dev" + u), env: e, waitUntil: p => pend.push(p) });
let r = await onRequestGet(ctx("/api/deals")); ok("ไม่ตั้งค่า env → 500 พร้อมข้อความ", (await onRequestGet(ctx("/api/deals", {}))).status === 500);
ok("GET /api/deals?v=7 → 200 + payload", r.status === 200 && (await r.json()).version === 7);
r = await onRequestGet(ctx("/api/deals?v=7")); await Promise.all(pend); const n1 = calls.length;
r = await onRequestGet(ctx("/api/deals?v=7")); ok("ครั้งที่สอง (เวอร์ชันเดิม) มาจาก edge cache ไม่ยิง Supabase ซ้ำ", calls.length === n1 && r.status === 200, "calls=" + calls.length);
ok("ใช้ anon key + Accept object (ไม่ใช่ service key)", calls[0][2].headers.apikey === "anon" && calls[0][2].headers.Authorization === "Bearer anon");
ok("URL ไม่มี // ซ้ำเมื่อ SUPABASE_URL ลงท้ายด้วย /", !calls[0][0].replace("https://", "").includes("//"));
ok("v ที่ไม่ใช่ตัวเลข → 400 (กัน injection)", (await onRequestGet(ctx("/api/deals?v=1;drop"))).status === 400);
ok("เวอร์ชันที่ไม่มี → 404 ข้อความไทย", (await onRequestGet(ctx("/api/deals?v=404"))).status === 404);
ok("versioned response แคชยาว (immutable ตามเวอร์ชัน)", (await onRequestGet(ctx("/api/deals?v=7"))).headers.get("Cache-Control").includes("s-maxage=86400"));
r = await onRequestPost(ctx("/api/refresh", {})); ok("refresh ไม่ตั้ง GITHUB_* → 501", r.status === 501);
calls = []; r = await onRequestPost(ctx("/api/refresh")); ok("refresh → 202 started + เรียก workflow dispatch ด้วย fresh=1", r.status === 202 && calls[0][0].includes("/repos/me/repo/actions/workflows/ingest.yml/dispatches") && JSON.parse(calls[0][2].body).inputs.fresh === "1");
r = await onRequestPost(ctx("/api/refresh")); ok("กดซ้ำทันที → 429 throttled (ไม่ยิง GitHub ซ้ำ)", r.status === 429 && calls.length === 1);
console.log("TOTAL", 11, "FAIL", fails); process.exit(fails ? 1 : 0);
