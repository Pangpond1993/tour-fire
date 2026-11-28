/* TOUR FIRE — 16 admin: วางลิงก์แหล่งข้อมูลใหม่ → ระบบตรวจจับและเริ่มดึงให้เอง (ใช้ได้เฉพาะโหมด Cloudflare + Supabase และต้องมีโทเค็นผู้ดูแล) */
(function () {
  const S = TF.S, u = TF.u, V = TF.views, esc = u.esc, fmt = u.fmt;
  const ST = { pending: ["รอตรวจ", "info"], active: ["เปิดใช้งาน", "ok"], needs_review: ["รออนุมัติ", "warn"], failed: ["ใช้ไม่ได้", "bad"] };
  const KINDS = { csv: "ไฟล์ CSV / Google Sheet", json: "JSON", auto_html: "หน้าเว็บ (อ่านอัตโนมัติ)" };
  let rows = null, err = "", busy = false, msg = null;
  const tok = () => { try { return sessionStorage.getItem("tf_admin") || ""; } catch (e) { return ""; } };
  const setTok = v => { try { v ? sessionStorage.setItem("tf_admin", v) : sessionStorage.removeItem("tf_admin"); } catch (e) {} };
  const dt = s => s ? new Date(s).toLocaleString("th-TH") : "-";
  async function load() {
    err = ""; try { rows = await TF.data.sb.get("tf_sources?select=id,url,name,kind,status,enabled,report,last_check_at,last_ok_at,last_error,added_at,note&order=added_at.desc"); }
    catch (e) { rows = []; err = /42P01|404|relation/.test(String(e.message)) ? "ยังไม่มีตาราง tf_sources — ต้องรันไฟล์ 0002_sources.sql ใน Supabase ก่อน" : "อ่านรายการจากฐานข้อมูลไม่ได้: " + String(e.message || e).slice(0, 100); }
    draw();
  }
  async function call(method, body) {
    if (!tok()) { msg = ["bad", "ใส่โทเค็นผู้ดูแลก่อน"]; draw(); return null; }
    busy = true; msg = ["info", "กำลังส่งคำสั่ง…"]; draw();
    try {
      const r = await fetch("/api/sources", { method, headers: { "Content-Type": "application/json", Authorization: "Bearer " + tok() }, body: JSON.stringify(body) });
      const j = await r.json().catch(() => ({})); busy = false;
      if (!r.ok) { msg = ["bad", j.error || ("ผิดพลาด " + r.status)]; draw(); return null; }
      msg = ["ok", method === "POST" ? "เพิ่มลิงก์แล้ว — " + (j.started ? "เริ่มรอบดึงข้อมูลแล้ว ผลจะขึ้นในไม่กี่นาที" : "ระบบจะตรวจในรอบดึงข้อมูลถัดไป (ทุก 20 นาที)") : "ทำรายการแล้ว" + (j.started ? " — เริ่มรอบดึงข้อมูลแล้ว" : "")]; await load(); return j;
    } catch (e) { busy = false; msg = ["bad", "ติดต่อ /api/sources ไม่ได้ (ต้องเปิดผ่าน Cloudflare Pages ที่ตั้งค่า Functions แล้ว)"]; draw(); return null; }
  }
  function card(r) {
    const [lb, cl] = ST[r.status] || [r.status, "info"], rp = r.report || {}, rs = rp.reasons || [], lr = rp.last_run;
    const acts = [r.status === "needs_review" ? ["approve", "อนุมัติให้ใช้ข้อมูลนี้"] : null, ["recheck", "ตรวจใหม่"], [r.enabled ? "disable" : "enable", r.enabled ? "ปิด" : "เปิด"]].filter(Boolean);
    return `<div class="srcblock" data-id="${esc(r.id)}"><div><h3 style="font-size:18px">${esc(r.name || r.id)}</h3><p style="margin:6px 0"><span class="mk ${cl}">${lb}</span>${r.enabled ? "" : ' <span class="mk warn">ปิดอยู่</span>'}</p><p class="mute" style="font-size:12px;margin:0">${esc(KINDS[r.kind] || "ยังไม่ทราบชนิด")}</p><a class="lnk" style="font-size:12.5px;word-break:break-all" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.url.replace(/^https?:\/\//, "").slice(0, 60))}</a></div>
      <div><div class="kv" style="font-size:13.5px"><span>ตรวจล่าสุด</span><b class="mono">${esc(dt(r.last_check_at))}</b></div><div class="kv" style="font-size:13.5px"><span>ดึงสำเร็จล่าสุด</span><b class="mono">${esc(dt(r.last_ok_at))}</b></div>
       ${rp.programs_in != null ? `<div class="kv" style="font-size:13.5px"><span>ตรวจพบ</span><b class="mono">${fmt(rp.programs_ok)}/${fmt(rp.programs_in)} โปรแกรม · ${fmt(rp.departures)} รอบ</b></div>` : ""}
       ${lr ? `<div class="kv" style="font-size:13.5px"><span>รอบล่าสุดดึงได้</span><b class="mono">${fmt(lr.programs)} โปรแกรม</b></div>` : ""}
       ${r.last_error ? `<div class="callout">${esc(r.last_error)}</div>` : ""}${rs.length && r.status !== "active" ? `<ul style="margin:6px 0 0 18px;font-size:13px;color:var(--ink-2)">${rs.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}
       ${(rp.samples || []).length ? `<p class="label" style="margin:var(--s3) 0 4px">ตัวอย่างที่อ่านได้ — เทียบกับหน้าเว็บต้นทางก่อนอนุมัติ</p>${rp.samples.slice(0, 3).map(s => `<div class="excl" style="grid-template-columns:1fr auto;padding:6px 0"><span>${esc(s.title)}${s.country ? " · " + esc(s.country) : ""}</span><span class="mono">${esc((s.first || {}).start || "")} ฿${fmt((s.first || {}).adult)}</span></div>`).join("")}` : ""}</div>
      <div style="display:flex;flex-direction:column;gap:var(--s2);align-items:flex-start">${acts.map(([a, t]) => `<button class="btn sm" data-act="${a}" ${busy ? "disabled" : ""}>${t}</button>`).join("")}<button class="btn sm" data-act="delete" ${busy ? "disabled" : ""}>ลบ</button></div></div>`;
  }
  function draw() {
    const el = u.$("#adminbox"); if (!el) return;
    const list = rows == null ? '<p class="mute">กำลังโหลด…</p>' : err ? `<div class="callout">${esc(err)}</div>` : rows.length ? rows.map(card).join("") : '<p class="mute" style="font-size:14px">ยังไม่มีลิงก์ที่เพิ่มเข้ามา</p>';
    el.innerHTML = `${msg ? `<div class="callout" role="status"><span class="mk ${msg[0]}">${msg[0] === "ok" ? "สำเร็จ" : msg[0] === "bad" ? "ไม่สำเร็จ" : "…"}</span> ${esc(msg[1])}</div>` : ""}<div class="sec-h"><span class="label">แหล่งที่เพิ่มเอง ${rows ? rows.length : ""}</span></div>${list}`;
  }
  V.admin = function () {
    const sup = TF.data.SHELL === "supabase" && TF.data.sb.ok();
    u.$("#main").innerHTML = `<div class="wrap"><div class="page-h"><span class="label">สำหรับผู้ดูแลระบบ</span><h1 class="h1">เพิ่มแหล่งข้อมูลใหม่ด้วยลิงก์</h1><p class="lede" style="margin-top:var(--s3)">วางลิงก์หน้าเว็บ ไฟล์ CSV/JSON หรือ Google Sheet ที่มีโปรแกรมทัวร์ ระบบจะตรวจว่าอ่านได้ไหม คัดข้อมูลที่ไม่ผ่านออก แล้วเริ่มดึงให้ทุก 20 นาที ระบบไม่แก้ราคาหรือวันที่ และถ้าไม่มั่นใจจะรอให้ผู้ดูแลตรวจตัวอย่างก่อนเปิดใช้</p></div>
     ${sup ? `<section><form id="addf" class="sform" style="grid-template-columns:1fr 1fr auto;align-items:end;gap:var(--s4)" autocomplete="off"><div class="field" style="grid-column:1/-1"><label for="atok">โทเค็นผู้ดูแล (เก็บในแท็บนี้เท่านั้น ปิดแท็บแล้วหาย)</label><input id="atok" type="password" value="${esc(tok())}" autocomplete="off"></div>
       <div class="field"><label for="aurl">ลิงก์แหล่งข้อมูล (https://)</label><input id="aurl" type="url" placeholder="https://example.com/fire-tour" required></div><div class="field"><label for="anm">ชื่อที่ใช้แสดง (ไม่บังคับ)</label><input id="anm" maxlength="60"></div><button class="btn pri" type="submit">เพิ่มลิงก์</button></form>
      <p class="mute" style="font-size:12.5px;max-width:70ch;margin-top:var(--s3)">รองรับ: หน้าเว็บที่เซิร์ฟเวอร์ส่งรายการทัวร์พร้อมวันที่และราคาแยกรายรอบ · ไฟล์ CSV/JSON · ลิงก์ Google Sheet (ต้องแชร์แบบ “ทุกคนที่มีลิงก์ดูได้”) — ไม่รองรับหน้าที่โหลดข้อมูลด้วย JavaScript หรือมีเฉพาะราคาเริ่มต้น</p></section><section class="sec" style="padding-top:var(--s6)" id="adminbox"></section>`
     : `<div class="callout"><b>หน้านี้ใช้ได้เมื่อติดตั้งแบบ Cloudflare + Supabase เท่านั้น</b> (โหมดปัจจุบัน: ${esc(TF.data.SHELL)}). ถ้าใช้งานบนเครื่องตัวเอง ให้วางลิงก์ด้วยคำสั่ง <span class="mono">python tourfire.py add-url "https://…"</span> — ดูวิธีทั้งหมดใน docs/ADD-A-SOURCE.md</div>`}</div>`;
    V.footer(); if (!sup) return;
    u.$("#addf").addEventListener("submit", async e => { e.preventDefault(); setTok(u.$("#atok").value.trim()); const j = await call("POST", { url: u.$("#aurl").value.trim(), name: u.$("#anm").value.trim() || undefined }); if (j) { u.$("#aurl").value = ""; u.$("#anm").value = ""; } });
    u.$("#atok").addEventListener("change", e => setTok(e.target.value.trim()));
    u.$("#adminbox").addEventListener("click", async e => {
      const b = e.target.closest("[data-act]"); if (!b || busy) return; const id = b.closest("[data-id]").dataset.id, a = b.dataset.act;
      if (a === "delete") { if (!confirm("ลบแหล่งนี้? ข้อมูลโปรแกรมของแหล่งนี้จะหายไปจากหน้าเว็บในรอบถัดไป")) return; await call("DELETE", { id }); } else await call("PATCH", { id, action: a });
    });
    rows = null; msg = null; draw(); load();
  };
})();
