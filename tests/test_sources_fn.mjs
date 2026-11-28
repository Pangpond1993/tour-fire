// ทดสอบ /api/sources (Cloudflare Pages Function) ด้วยตัวจำลอง fetch/caches — ทดสอบตรรกะ ไม่ใช่ runtime จริง
import { onRequest, checkUrl, safeEqual } from "../cloudflare/functions/api/sources.js";
let fails = 0, n = 0; const ok = (t, c, x = "") => { n++; console.log((c ? "PASS " : "FAIL ") + t + (x ? "  — " + x : "")); if (!c) fails++; };
const store = new Map(); globalThis.caches = { default: { match: async k => store.get(k.url)?.clone(), put: async (k, r) => { store.set(k.url, r); } } };
let calls = [], rows = new Map();
globalThis.fetch = async (url, init = {}) => { url = String(url); calls.push([url, init.method || "GET", init.body ? JSON.parse(init.body) : null]);
  if (url.includes("api.github.com")) return new Response(null, { status: 204 });
  if (url.includes("/rest/v1/tf_sources")) {
    if (init.method === "POST") { const b = JSON.parse(init.body); if (rows.has(b.id)) return new Response("[]", { status: 201 }); rows.set(b.id, { ...b, status: "pending" }); return new Response(JSON.stringify([b]), { status: 201 }); }
    if (init.method === "GET") { const id = decodeURIComponent(url.match(/id=eq\.([^&]+)/)[1]); const r = rows.get(id); return new Response(JSON.stringify(r ? [r] : []), { status: 200 }); }
    return new Response(null, { status: 204 }); }
  return new Response("x", { status: 500 }); };
const env = { ADMIN_TOKEN: "t".repeat(30), SUPABASE_URL: "https://x.supabase.co/", SUPABASE_SERVICE_KEY: "svc", GITHUB_TOKEN: "g", GITHUB_REPO: "me/repo" };
let ip = 0; const req = (method, body, tok = env.ADMIN_TOKEN, e = env) => onRequest({ request: new Request("https://s.pages.dev/api/sources", { method, headers: { "CF-Connecting-IP": "1.1." + (ip++ % 200) + ".1", Authorization: tok ? "Bearer " + tok : "", "Content-Type": "application/json" }, body: method === "GET" ? undefined : typeof body === "string" ? body : JSON.stringify(body) }), env: e });
ok("safeEqual", safeEqual("abc", "abc") && !safeEqual("abc", "abd") && !safeEqual("abc", "abcd"));
for (const [u, good] of [["https://example.com/fire", true], ["http://example.com", false], ["https://localhost/x", false], ["https://127.0.0.1/x", false], ["https://[::1]/x", false], ["https://10.0.0.5/x", false], ["https://a.internal/x", false], ["https://user:pw@example.com/", false], ["ftp://example.com", false], ["not a url", false], ["https://intranet/x", false]]) ok("checkUrl " + u, (checkUrl(u) === null) === good, String(checkUrl(u)));
ok("ไม่ตั้ง env → 501", (await req("POST", {}, env.ADMIN_TOKEN, {})).status === 501);
ok("GET → 405", (await req("GET", "")).status === 405);
ok("ไม่มีโทเค็น → 401", (await req("POST", { url: "https://example.com/x" }, "")).status === 401);
ok("โทเค็นผิด → 401", (await req("POST", { url: "https://example.com/x" }, "wrong")).status === 401);
ok("ไม่เรียก Supabase เมื่อโทเค็นผิด", !calls.some(c => c[0].includes("supabase")));
ok("body ไม่ใช่ JSON → 400", (await req("POST", "{bad")).status === 400);
ok("ลิงก์ http → 400", (await req("POST", { url: "http://example.com/x" })).status === 400);
calls = []; let r = await req("POST", { url: "https://example.com/fire", name: "ตัวอย่าง Travel" }); const j = await r.json();
ok("เพิ่มลิงก์ → 201 pending + started", r.status === 201 && j.ok && j.status === "pending" && j.started === true, JSON.stringify(j));
const post = calls.find(c => c[1] === "POST" && c[0].includes("tf_sources"));
ok("ใช้ service key ฝั่งเซิร์ฟเวอร์ + id เป็น slug ปลอดภัย", post && /^[a-z0-9_]{3,40}$/.test(post[2].id) && post[2].url === "https://example.com/fire");
r = await req("POST", { url: "https://example.com/fire", name: "ตัวอย่าง Travel" }); ok("เพิ่มลิงก์ซ้ำ → 409", r.status === 409);
const id = j.id;
r = await req("PATCH", { id, action: "approve" }); ok("approve เมื่อยังเป็น pending → 409", r.status === 409);
rows.get(id).status = "needs_review"; rows.get(id).config = { kind: "csv" }; calls = [];
r = await req("PATCH", { id, action: "approve" }); ok("approve needs_review → 200 + เริ่มรอบดึง", r.status === 200 && calls.some(c => c[1] === "PATCH" && c[2].status === "active") && calls.some(c => c[0].includes("dispatches")));
calls = []; r = await req("PATCH", { id, action: "disable" }); ok("disable → enabled=false", r.status === 200 && calls[0][2].enabled === false);
r = await req("PATCH", { id, action: "recheck" }); ok("recheck → status=pending", r.status === 200 && calls.at(-2)[2].status === "pending");
r = await req("PATCH", { id, action: "nuke" }); ok("action แปลก → 400", r.status === 400);
r = await req("PATCH", { id: "x'; drop", action: "enable" }); ok("id แปลก → 400 (กัน injection)", r.status === 400);
r = await req("DELETE", { id }); ok("delete → 200", r.status === 200);
const e2 = { ...env, GITHUB_TOKEN: "" }; r = await req("POST", { url: "https://example.org/a" }, env.ADMIN_TOKEN, e2); ok("ไม่มี GITHUB_TOKEN → ยังเพิ่มได้ started=false", r.status === 201 && (await r.json()).started === false);
let last; for (let i = 0; i < 7; i++) last = await onRequest({ request: new Request("https://s.pages.dev/api/sources", { method: "POST", headers: { "CF-Connecting-IP": "9.9.9.9", Authorization: "Bearer bad" }, body: "{}" }), env });
ok("ลองโทเค็นผิดซ้ำ → 429", last.status === 429);
console.log("TOTAL", n, "FAIL", fails); process.exit(fails ? 1 : 0);
