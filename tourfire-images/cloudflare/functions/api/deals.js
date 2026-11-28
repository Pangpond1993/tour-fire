// Cloudflare Pages Function: GET /api/deals?v=<version>
// ดึง snapshot จาก Supabase แล้วแคชที่ edge ของ Cloudflare "แยกตามเวอร์ชัน" (เวอร์ชันเดิมไม่เปลี่ยนเนื้อหา) → ลด egress/โหลดของ Supabase และโหลดเร็วขึ้น
// ตัวแปรสภาพแวดล้อม (Pages → Settings → Environment variables): SUPABASE_URL, SUPABASE_ANON_KEY  (anon key เปิดเผยได้ เพราะ RLS อนุญาตอ่านอย่างเดียว)
const J = (o, status, extra = {}) => new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...extra } });

export async function onRequestGet({ request, env, waitUntil }) {
  const base = (env.SUPABASE_URL || "").replace(/\/$/, "");
  if (!base || !env.SUPABASE_ANON_KEY) return J({ error: "SUPABASE_URL / SUPABASE_ANON_KEY ยังไม่ได้ตั้งค่าใน Cloudflare Pages" }, 500);
  const v = new URL(request.url).searchParams.get("v");
  if (v !== null && !/^\d{1,9}$/.test(v)) return J({ error: "bad version" }, 400);
  const filter = v ? `version=eq.${v}` : "order=version.desc&limit=1";
  const cacheKey = new Request(new URL(`/api/deals?v=${v || "latest"}`, request.url).toString());
  const cache = typeof caches !== "undefined" ? caches.default : null;
  if (cache) { const hit = await cache.match(cacheKey); if (hit) return hit; }
  const up = await fetch(`${base}/rest/v1/tf_snapshots?select=payload&${filter}`, {
    headers: { apikey: env.SUPABASE_ANON_KEY, Authorization: `Bearer ${env.SUPABASE_ANON_KEY}`, Accept: "application/vnd.pgrst.object+json" },
  });
  if (up.status === 406) return J({ error: "ยังไม่มี snapshot ในฐานข้อมูล (ตัวดึงข้อมูลยังไม่เคยรัน)" }, 404);
  if (!up.ok) return J({ error: `upstream ${up.status}` }, 502);
  const row = await up.json();
  // เวอร์ชันที่ระบุแล้วเนื้อหาคงที่ → แคชนาน; ไม่ระบุ (latest) → แคชสั้น
  const ttl = v ? "public, max-age=3600, s-maxage=86400" : "public, max-age=15, s-maxage=30";
  const res = new Response(JSON.stringify(row.payload), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": ttl } });
  if (cache) waitUntil(cache.put(cacheKey, res.clone()));
  return res;
}
