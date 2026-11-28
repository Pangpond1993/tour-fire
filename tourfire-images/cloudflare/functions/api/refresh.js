// Cloudflare Pages Function: POST /api/refresh — สั่งให้ GitHub Actions รัน workflow ดึงข้อมูลทันที (ปุ่ม "อัปเดต" บนหน้าเว็บ)
// ต้องตั้ง (Pages → Settings → Environment variables, แบบ Secret สำหรับโทเคน):
//   GITHUB_TOKEN  = fine-grained PAT สิทธิ์ "Actions: Read and write" ของ repo นี้เท่านั้น
//   GITHUB_REPO   = owner/repo        [GITHUB_WORKFLOW = ingest.yml]  [GITHUB_REF = main]
// ไม่ได้ตั้งค่า → ตอบ 501 และหน้าเว็บจะทำงานแบบ "ตรวจข้อมูลใหม่" แทน (ไม่ได้สั่งดึง)
// กันกดรัว: ล็อก 5 นาทีต่อจุดให้บริการ (Cache API) + GitHub concurrency ใน workflow ทำให้รันซ้อนกันไม่ได้
const J = (o, status) => new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });

export async function onRequestPost({ request, env }) {
  if (!env.GITHUB_TOKEN || !env.GITHUB_REPO) return J({ status: "unavailable" }, 501);
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const lock = new Request(new URL("/__refresh_lock", request.url).toString());
  if (cache && (await cache.match(lock))) return J({ status: "throttled", retry_after: 300 }, 429);
  const r = await fetch(`https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/${env.GITHUB_WORKFLOW || "ingest.yml"}/dispatches`, {
    method: "POST",
    headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "tour-fire", "X-GitHub-Api-Version": "2022-11-28" },
    body: JSON.stringify({ ref: env.GITHUB_REF || "main", inputs: { fresh: "1" } }),
  });
  if (r.status !== 204) return J({ status: "error", code: r.status }, 502);
  if (cache) await cache.put(lock, new Response("1", { headers: { "Cache-Control": "max-age=300" } }));
  return J({ status: "started" }, 202);
}
