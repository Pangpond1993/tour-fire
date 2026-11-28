// Cloudflare Pages Function: /api/sources — หน้าจัดการ "วางลิงก์แหล่งข้อมูลใหม่" (เฉพาะผู้ดูแลที่มี ADMIN_TOKEN)
//   POST   {url, name?}        เพิ่มลิงก์ (สถานะ pending) → ตัวดึงข้อมูลรอบถัดไปตรวจจับ/ตรวจคุณภาพ/เปิดใช้ให้เอง
//   PATCH  {id, action}        action = enable | disable | recheck | approve
//   DELETE {id}                ลบแหล่ง
// ตั้งค่าใน Pages → Settings → Environment variables (แบบ Secret):  ADMIN_TOKEN (สุ่มยาว ≥24 ตัว) · SUPABASE_URL · SUPABASE_SERVICE_KEY
// ไม่บังคับ: GITHUB_TOKEN + GITHUB_REPO — ให้เริ่มรอบดึงข้อมูลทันทีหลังเพิ่มลิงก์
// ความปลอดภัย: ตรวจโทเค็นแบบเวลาคงที่ · จำกัดความถี่ต่อ IP · กรองลิงก์ที่ไม่ใช่ https/ชี้ไปเครือข่ายภายใน (ด่านสุดท้ายอยู่ที่ตัวดึงข้อมูลฝั่งเซิร์ฟเวอร์ ซึ่งกัน SSRF และรีไดเรกต์)
const J = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });
const enc = new TextEncoder();

export function safeEqual(a, b) {
  const x = enc.encode(String(a)), y = enc.encode(String(b)); if (x.length !== y.length) return false;
  let d = 0; for (let i = 0; i < x.length; i++) d |= x[i] ^ y[i]; return d === 0;
}
export function checkUrl(raw) {
  let u; try { u = new URL(String(raw).trim()); } catch { return "ลิงก์ไม่ถูกต้อง"; }
  if (u.protocol !== "https:") return "ต้องเป็นลิงก์ https:// เท่านั้น";
  if (String(raw).length > 500) return "ลิงก์ยาวเกินไป";
  if (u.username || u.password) return "ลิงก์ห้ามมีชื่อผู้ใช้/รหัสผ่าน";
  const h = u.hostname.toLowerCase();
  if (h === "localhost" || h.endsWith(".local") || h.endsWith(".internal") || !h.includes(".")) return "ไม่รับโฮสต์ภายใน";
  if (/^\d+\.\d+\.\d+\.\d+$/.test(h) || h.includes(":") || h.startsWith("[")) return "ไม่รับลิงก์ที่เป็นที่อยู่ IP";
  return null;
}
async function slug(url, name) {
  const host = new URL(url).hostname.replace(/^www\./, ""), base = (name || host).toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "").slice(0, 18) || "src";
  const h = await crypto.subtle.digest("SHA-1", enc.encode(url)); return base + "_" + [...new Uint8Array(h)].slice(0, 3).map(b => b.toString(16).padStart(2, "0")).join("");
}
async function limited(request, key, max) {
  const cache = typeof caches !== "undefined" ? caches.default : null; if (!cache) return false;
  const ip = request.headers.get("CF-Connecting-IP") || "x", k = new Request(`https://rl.local/${key}/${ip}/${Math.floor(Date.now() / 60000)}`);
  const hit = await cache.match(k); const n = hit ? parseInt(await hit.text()) + 1 : 1;
  await cache.put(k, new Response(String(n), { headers: { "Cache-Control": "max-age=70" } })); return n > max;
}
async function sb(env, method, path, body, prefer) {
  const r = await fetch(`${env.SUPABASE_URL.replace(/\/$/, "")}/rest/v1/${path}`, { method, headers: { apikey: env.SUPABASE_SERVICE_KEY, Authorization: `Bearer ${env.SUPABASE_SERVICE_KEY}`, "Content-Type": "application/json", ...(prefer ? { Prefer: prefer } : {}) }, body: body ? JSON.stringify(body) : undefined });
  const t = await r.text(); return { status: r.status, data: t ? JSON.parse(t) : null };
}
async function dispatch(env) {
  if (!env.GITHUB_TOKEN || !env.GITHUB_REPO) return false;
  const r = await fetch(`https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/${env.GITHUB_WORKFLOW || "ingest.yml"}/dispatches`, { method: "POST", headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "tour-fire", "X-GitHub-Api-Version": "2022-11-28" }, body: JSON.stringify({ ref: env.GITHUB_REF || "main", inputs: { fresh: "0" } }) });
  return r.status === 204;
}
export async function onRequest({ request, env }) {
  if (!env.ADMIN_TOKEN || !env.SUPABASE_URL || !env.SUPABASE_SERVICE_KEY) return J({ error: "ยังไม่ได้ตั้งค่า ADMIN_TOKEN / SUPABASE_URL / SUPABASE_SERVICE_KEY ใน Cloudflare Pages" }, 501);
  if (!["POST", "PATCH", "DELETE"].includes(request.method)) return J({ error: "method not allowed" }, 405);
  if (await limited(request, "all", 30)) return J({ error: "เรียกบ่อยเกินไป รอสักครู่" }, 429);
  const tok = (request.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  if (!tok || !safeEqual(tok, env.ADMIN_TOKEN)) { if (await limited(request, "bad", 5)) return J({ error: "ลองผิดบ่อยเกินไป รอสักครู่" }, 429); return J({ error: "โทเค็นผู้ดูแลไม่ถูกต้อง" }, 401); }
  let b; try { b = await request.json(); } catch { return J({ error: "ข้อมูลที่ส่งมาไม่ใช่ JSON" }, 400); }
  if (request.method === "POST") {
    const bad = checkUrl(b.url); if (bad) return J({ error: bad }, 400);
    const name = b.name ? String(b.name).trim().slice(0, 60) : null, url = String(b.url).trim(), id = await slug(url, name);
    const r = await sb(env, "POST", "tf_sources?on_conflict=id", { id, url, name }, "resolution=ignore-duplicates,return=representation");
    if (r.status >= 300) return J({ error: "บันทึกฐานข้อมูลไม่สำเร็จ", code: r.status }, 502);
    if (!r.data || !r.data.length) return J({ error: "มีลิงก์นี้อยู่ในระบบแล้ว", id }, 409);
    return J({ ok: true, id, status: "pending", started: await dispatch(env) }, 201);
  }
  const id = String(b.id || ""); if (!/^[a-z0-9_]{3,40}$/.test(id)) return J({ error: "id ไม่ถูกต้อง" }, 400);
  const q = `tf_sources?id=eq.${encodeURIComponent(id)}`;
  if (request.method === "DELETE") { const r = await sb(env, "DELETE", q, null, "return=minimal"); return r.status < 300 ? J({ ok: true }) : J({ error: "ลบไม่สำเร็จ" }, 502); }
  const patch = { enable: { enabled: true }, disable: { enabled: false }, recheck: { status: "pending", enabled: true } }[b.action];
  if (b.action === "approve") {
    const cur = await sb(env, "GET", q + "&select=status,config"); const row = cur.data && cur.data[0];
    if (!row) return J({ error: "ไม่พบแหล่งนี้" }, 404); if (row.status !== "needs_review" || !row.config) return J({ error: "อนุมัติได้เฉพาะแหล่งที่อยู่ในสถานะ 'รอตรวจ' และมีค่าตั้งค่าแล้ว" }, 409);
    const r = await sb(env, "PATCH", q, { status: "active", note: "อนุมัติโดยผู้ดูแล" }, "return=minimal"); return r.status < 300 ? J({ ok: true, started: await dispatch(env) }) : J({ error: "อนุมัติไม่สำเร็จ" }, 502);
  }
  if (!patch) return J({ error: "action ไม่ถูกต้อง" }, 400);
  const r = await sb(env, "PATCH", q, patch, "return=minimal"); return r.status < 300 ? J({ ok: true, started: b.action === "recheck" ? await dispatch(env) : false }) : J({ error: "แก้ไขไม่สำเร็จ" }, 502);
}
