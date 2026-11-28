/* TOUR FIRE — 06 update: ปุ่ม Update + สรุปการอัปเดต (ตรวจล่าสุดเมื่อไหร่ มีอะไรเพิ่ม/หาย/เปลี่ยนเท่าไหร่)
   สรุปคำนวณที่ pipeline.summarize() เทียบกับรอบก่อนหน้า — หน้านี้แค่แสดงผล ไม่คิดตัวเลขเอง */
(function () {
  const S = TF.S, u = TF.u, esc = u.esc, fmt = u.fmt;
  const NAME = { programs_new: "โปรแกรมใหม่", departures_new: "รอบเดินทางใหม่", price_drops: "ราคาลด", price_rises: "ราคาขึ้น", fire_new: "ดีลไฟไหม้ใหม่", programs_gone: "โปรแกรมที่หายไป", departures_closed: "รอบที่ปิด/หายไป", departures_departed: "รอบที่ออกเดินทางแล้ว", now_full: "รอบที่เต็มใหม่" };
  const MAIN = ["programs_new", "departures_new", "price_drops", "price_rises", "fire_new", "programs_gone"];
  const tm = s => s ? new Date(s).toLocaleString("th-TH", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "-";
  const U = TF.update = {
    pending: false, base: null, timer: null, poll: null,
    last: () => (S.D.update_log || [])[0] || null,
    mode() { const sh = TF.data.SHELL; return sh === "live" ? "server" : sh === "supabase" ? ((window.TF_CONFIG || {}).refresh ? "remote" : "recheck") : "none"; },
    parts(c, keys) { return (keys || MAIN).filter(k => c[k]).map(k => `${NAME[k]} ${k === "programs_gone" ? "−" : (k === "price_drops" || k === "price_rises") ? "" : "+"}${fmt(c[k])}`); },
    line(sm) { if (!sm) return ""; if (sm.first) return "ชุดข้อมูลแรก (ยังไม่มีรอบก่อนหน้าให้เทียบ)"; const p = U.parts(sm.counts); return p.length ? p.join(" · ") : "ไม่มีการเปลี่ยนแปลง"; },
    btn() {
      const b = u.$("#updbtn"); if (!b) return; const m = U.mode(), busy = U.pending || (S.running && m !== "none" && m !== "recheck");
      b.disabled = m === "none" || busy; b.classList.toggle("busy", busy);
      b.querySelector("span").textContent = busy ? "กำลังอัปเดต…" : "อัปเดต";
      b.title = m === "none" ? "โหมดสแนปช็อต: ไม่มีเซิร์ฟเวอร์ให้อัปเดต (เปิดเวอร์ชันออนไลน์เพื่อใช้ปุ่มนี้)" : m === "recheck" ? "ตรวจว่ามีข้อมูลใหม่ในฐานข้อมูลหรือไม่ (ตัวดึงข้อมูลทำงานตามรอบของมันเอง)" : "สั่งดึงข้อมูลจากเว็บต้นทางทันที (ใช้เวลา ~3–6 นาที)";
    },
    done(msg) { U.pending = false; clearTimeout(U.timer); clearInterval(U.poll); if (msg) u.toast(msg, 9000); U.btn(); },
    async run() {
      const m = U.mode(); if (m === "none") { u.toast("โหมดสแนปช็อต: ไม่มีเซิร์ฟเวอร์ให้อัปเดต"); return; }
      U.base = S.updated;
      if (m === "recheck") { U.pending = true; U.btn(); await TF.data.reload(true); U.pending = false; U.btn(); if (S.updated === U.base) u.toast("ตรวจแล้ว: ยังไม่มีข้อมูลใหม่ในฐานข้อมูล (ตัวดึงข้อมูลอัปเดตตามรอบ)"); return; }
      try {
        const r = await fetch("/api/refresh", { method: "POST" }), j = await r.json().catch(() => ({}));
        if (r.status === 429) { u.toast("เพิ่งอัปเดตไป — ลองใหม่ได้ใน " + (j.retry_after || 120) + " วินาที"); return; }
        if (r.status === 501) { u.toast("เซิร์ฟเวอร์ยังไม่ได้ตั้งค่าปุ่มอัปเดต (GITHUB_TOKEN/GITHUB_REPO)"); return; }
        if (!r.ok) { u.toast("สั่งอัปเดตไม่สำเร็จ (" + r.status + ")"); return; }
        U.pending = true; U.btn(); u.toast(j.status === "running" ? "กำลังอัปเดตอยู่แล้ว รอสักครู่…" : "เริ่มอัปเดตแล้ว — ใช้เวลาประมาณ " + (m === "remote" ? "3–6" : "3–6") + " นาที", 6000);
        clearTimeout(U.timer); U.timer = setTimeout(() => U.done("การอัปเดตใช้เวลานานกว่าปกติ — ลองดูสถานะที่หน้า “ระบบ”"), 12 * 60000);
        clearInterval(U.poll); if (m === "remote" || !S.sse) U.poll = setInterval(() => TF.data.check(), 20000);
      } catch (e) { u.toast("ติดต่อเซิร์ฟเวอร์ไม่ได้"); }
    },
    /* เรียกทุกครั้งที่ได้ข้อมูลใหม่ */
    onData(hadData, prevUpdated, prevLogTs) {
      U.btn();
      const lg = U.last(), newChange = lg && lg.ts !== prevLogTs && hadData;
      if (U.pending && S.updated !== U.base) U.done(newChange ? "อัปเดตแล้ว: " + U.line(lg) : "อัปเดตแล้ว: ไม่มีการเปลี่ยนแปลง");
      else if (hadData && newChange && !U.pending) u.toast("ข้อมูลอัปเดต: " + U.line(lg), 8000);
    },
    banner() {
      const el = u.$("#updbanner"); if (!el) return; const lg = U.last();
      el.innerHTML = `<div class="upd"><div class="u1"><b>ตรวจข้อมูลล่าสุด</b> ${esc(tm(S.updated))}${S.updated ? ` <span class="mut">(${TF.views.ago(S.updated)}ที่แล้ว)</span>` : ""}</div>
        <div class="u2">${lg ? `<b>เปลี่ยนแปลงล่าสุด</b> ${esc(tm(lg.ts))} — ${lg.first ? esc(U.line(lg)) + ` · ${fmt(lg.totals.programs)} โปรแกรม` : esc(U.line(lg))}` : "ยังไม่มีบันทึกการเปลี่ยนแปลง (รอรอบถัดไป)"}</div>
        <button class="lnk" data-modal="update">รายละเอียดการอัปเดต ›</button></div>`;
    },
    html() {
      const L = S.D.update_log || [], lg = L[0], c = lg && lg.counts, T = lg && lg.totals, P = lg && lg.totals_prev, ic = TF.ic;
      const sign = (k, n) => n ? ((k === "programs_gone" || k === "departures_closed" || k === "departures_departed") ? "−" : (k === "price_drops" || k === "price_rises" || k === "now_full") ? "" : "+") : "";
      const grid = c ? `<div class="facts" style="grid-template-columns:repeat(3,1fr);margin:var(--s4) 0">${Object.keys(NAME).map(k => `<div style="margin-right:0;padding-right:var(--s3)"><b style="font-size:22px">${sign(k, c[k])}${fmt(c[k])}</b><span>${NAME[k]}</span></div>`).join("")}</div>` : "";
      const by = lg && Object.keys(lg.by_source || {}).length ? `<div class="tw"><table><tr><th>เว็บ</th><th class="r">โปรแกรมใหม่</th><th class="r">รอบใหม่</th><th class="r">ราคาลด</th><th class="r">ราคาขึ้น</th><th class="r">ไฟไหม้ใหม่</th><th class="r">หาย</th></tr>${Object.entries(lg.by_source).map(([k, v]) => `<tr><td>${esc(k)}</td>${["programs_new", "departures_new", "price_drops", "price_rises", "fire_new", "programs_gone"].map(f => `<td class="r mono">${fmt(v[f] || 0)}</td>`).join("")}</tr>`).join("")}</table></div>` : "";
      const sm = lg && lg.samples || {}, lst = (arr, f) => (arr || []).length ? `<ul class="list-plain">${arr.map(f).join("")}</ul>` : "";
      const href = x => x.key && S.byKey.has(x.key) ? TF.views.href.tour(x.key) : x.url, ext = x => x.key && S.byKey.has(x.key) ? "" : ' target="_blank" rel="noopener noreferrer"';
      return `<div class="top"><h2 class="h2">การอัปเดตข้อมูล</h2><button class="ib" data-close aria-label="ปิด">${ic("close")}</button></div>
        <div class="kv" style="font-size:14px"><b>ตรวจข้อมูลล่าสุด</b><span>${esc(tm(S.updated))}${S.updated ? " (" + TF.views.ago(S.updated) + "ที่แล้ว)" : ""}</span></div>
        <div class="kv" style="font-size:14px"><b>รอบตรวจถัดไป</b><span>${S.nextRun ? esc(tm(S.nextRun)) : "-"}</span></div>
        ${lg ? `<div class="kv" style="font-size:14px"><b>เปลี่ยนแปลงล่าสุด</b><span>${esc(tm(lg.ts))}${lg.seconds ? " · ดึง " + Math.round(lg.seconds) + " วินาที" : ""}${lg.manual ? " · สั่งด้วยปุ่มอัปเดต" : ""}</span></div>` : ""}
        ${!lg ? '<p class="mute" style="margin-top:var(--s4)">ยังไม่มีการเปลี่ยนแปลงที่บันทึกไว้</p>' : lg.first ? `<p style="margin-top:var(--s4)">ชุดข้อมูลแรก: ${fmt(T.programs)} โปรแกรม · ${fmt(T.departures)} รอบเดินทาง · ไฟไหม้ ${fmt(T.fire_programs)} โปรแกรม (ยังไม่มีรอบก่อนหน้าให้เทียบ)</p>` : `${grid}
        <p style="font-size:13.5px;margin:0 0 var(--s3)">รวมตอนนี้: <b class="mono">${fmt(T.programs)}</b> โปรแกรม (เดิม ${fmt(P.programs)}) · <b class="mono">${fmt(T.departures)}</b> รอบ (เดิม ${fmt(P.departures)}) · ไฟไหม้ <b class="mono">${fmt(T.fire_programs)}</b> (เดิม ${fmt(P.fire_programs)})</p>${by}
        ${(sm.programs_new || []).length ? '<h3 class="label" style="margin:var(--s5) 0 4px">โปรแกรมใหม่ (ตัวอย่าง)</h3>' : ""}${lst(sm.programs_new, x => `<li><span><a href="${esc(href(x))}"${ext(x)}>${esc(x.title)}</a><br><span class="mute" style="font-size:12.5px">${esc(x.source)} · ${esc(x.country)}</span></span><span class="v">${x.price ? fmt(x.price) : ""}</span></li>`)}
        ${(sm.price_drops || []).length ? '<h3 class="label" style="margin:var(--s5) 0 4px">ราคาลดมากสุด</h3>' : ""}${lst(sm.price_drops, x => `<li><span><a href="${esc(href(x))}"${ext(x)}>${esc(x.title)}</a><br><span class="mute" style="font-size:12.5px">${esc(u.dshort(x.start))} · ${esc(x.source)}</span></span><span class="v"><s>${fmt(x.was)}</s>${fmt(x.now)} <span style="color:var(--fire)">−${Math.round((1 - x.now / x.was) * 100)}%</span></span></li>`)}
        ${(sm.programs_gone || []).length ? '<h3 class="label" style="margin:var(--s5) 0 4px">หายไปจากเว็บต้นทาง (ตัวอย่าง)</h3>' : ""}${lst(sm.programs_gone, x => `<li><span>${esc(x.title)}</span><span class="v">${esc(x.source)}</span></li>`)}`}
        ${L.length > 1 ? `<h3 class="label" style="margin:var(--s6) 0 4px">ประวัติการเปลี่ยนแปลง (${L.length} ครั้งล่าสุด)</h3>${L.slice(0, 12).map(x => `<div class="kv" style="font-size:13.5px"><span class="mono">${esc(tm(x.ts))}${x.manual ? " *" : ""}</span><span style="white-space:normal">${esc(U.line(x))}</span></div>`).join("")}` : ""}
        <p class="mute" style="font-size:12px;margin-top:var(--s4)">นับเทียบกับรอบก่อนหน้า · “รอบเดินทาง” นับเป็นคู่ (โปรแกรม, วันออกเดินทาง) ที่ราคาต่ำสุด · ราคาลด/ขึ้น = ราคาต่ำสุดของรอบเปลี่ยน · * = สั่งด้วยปุ่มอัปเดต</p>`;
    }
  };
})();
