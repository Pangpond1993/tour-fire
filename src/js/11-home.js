/* TOUR FIRE — 11 home: หน้าแรก (ป้ายขาออก · ค้นหา · เปลี่ยนแปลงล่าสุด · ดัชนีประเทศ · Deal แนะนำ · แหล่งข้อมูล) */
(function () {
  const S = TF.S, u = TF.u, V = TF.views, esc = u.esc, fmt = u.fmt, ic = TF.ic, R = TF.rank;
  const secHead = (label, right) => `<div class="sec-h"><span class="label">${label}</span>${right || ""}</div>`;
  V.srcName = k => { const sv = (S.D.status || {})[k]; if (sv && sv.name) return sv.name; const n = k.toLowerCase().replace(/ /g, ""); const p = S.D.programs.find(x => x.source.toLowerCase().replace(/ /g, "").startsWith(n)); return p ? p.source : k; };
  V.stats = function () {
    const P = S.D.programs; let deps = 0, minD = null, maxD = null, fire = 0;
    for (const p of P) { let f = false; for (const d of p._deps) { if (d.seat === "full") continue; deps++; if (d.fire) { f = true; if (!minD || d.price < minD.d.price) minD = { p, d }; } if (!maxD || d.discount > maxD.d.discount) maxD = { p, d }; } if (f) fire++; }
    const st = S.D.status || {}, ok = Object.values(st).filter(x => x.ok).length;
    return { programs: P.length, fire, countries: new Set(P.map(p => p.country)).size, deps, minD, maxD, ok, total: Object.keys(st).length };
  };
  V.destIndex = function () {
    const m = new Map(); for (const p of S.D.programs) { const o = V.open(p); if (!o.length) continue; let c = m.get(p.country); if (!c) m.set(p.country, c = { n: 0, min: 1e12, region: p.region }); c.n++; c.min = Math.min(c.min, ...o.map(d => d.price)); }
    const regs = {}; for (const [k, v] of m) (regs[v.region] ??= []).push([k, v]);
    return Object.entries(regs).map(([r, a]) => [r, a.sort((x, y) => y[1].n - x[1].n)]).sort((a, b) => b[1].reduce((s, x) => s + x[1].n, 0) - a[1].reduce((s, x) => s + x[1].n, 0));
  };
  V.picks = function () {
    const c = []; for (const p of S.D.programs) { const o = V.open(p); if (!o.length) continue; const d = o.reduce((a, x) => (x.rank || 0) > (a.rank || 0) ? x : a); if ((d.badges || []).includes("recommended")) c.push([p, d]); }
    c.sort((a, b) => b[1].rank - a[1].rank); const out = [], seen = new Set(); for (const [p, d] of c) { if (seen.has(p.country)) continue; seen.add(p.country); out.push([p, d]); if (out.length === 3) break; } return out;
  };
  const lnk = x => x.key && S.byKey.has(x.key) ? V.href.tour(x.key) : x.url, ext = x => x.key && S.byKey.has(x.key) ? "" : ' target="_blank" rel="noopener noreferrer"';
  V.home = function () {
    const s = V.stats(), F = S.F, lg = TF.update.last(), dest = V.destIndex(), pk = V.picks(), srcs = Object.entries(S.D.status || {});
    const sm = (lg && lg.samples) || {}, c = (lg && lg.counts) || {};
    u.$("#main").innerHTML = `<div class="wrap">
    <section class="hero"><div class="copy"><span class="label">รอบเดินทางที่ใกล้ออก · ราคาลดตามที่เว็บต้นทางแจ้ง</span>
      <h1 class="h1">ดูก่อนว่ารอบไหนออกเดินทางเร็ว และราคาลดลงเท่าไหร่</h1>
      <p class="lede">รวมโปรแกรมและรอบเดินทางจริงจาก ${s.total} เว็บทัวร์ไว้ที่เดียว เทียบราคาข้ามเว็บ ตรวจที่มาของข้อมูลได้ทุกรายการ แล้วไปจองกับผู้จัดโดยตรง</p>
      <form class="sform" id="hsearch" role="search"><div class="field"><label for="hq">ค้นหา</label><input id="hq" value="${esc(F.q)}" placeholder="จุดหมาย ไม่ลงร้าน 5 วัน งบ 20000" autocomplete="off"></div>
        <div class="field"><label for="hfrom">ออกเดินทางตั้งแต่</label><input type="date" id="hfrom" value="${esc(F.from)}"></div><div class="field"><label for="hto">ถึงวันที่</label><input type="date" id="hto" value="${esc(F.to)}"></div>
        <div class="field"><label for="hmax">งบสูงสุด (บาท)</label><input type="number" inputmode="numeric" min="0" step="500" id="hmax" value="${esc(F.pmax)}" placeholder="ไม่จำกัด"></div>
        <div class="go"><button class="btn pri" type="submit">${ic("search")}ค้นหาทัวร์</button><span class="mute" style="font-size:13px">หรือ <a class="lnk" href="#deals">ดู Deal ที่คัดตามเกณฑ์</a> · <a class="lnk" href="#calendar">เปิดปฏิทิน</a></span></div></form>
    </div><div id="board">${V.board(8)}</div></section>
    <div class="facts" aria-label="ภาพรวมข้อมูล"><div><b>${fmt(s.programs)}</b><span>โปรแกรมทั้งหมด</span></div><div><b>${fmt(s.fire)}</b><span>โปรแกรมไฟไหม้</span></div><div><b>${fmt(s.countries)}</b><span>ประเทศ</span></div><div><b>${fmt(s.deps)}</b><span>รอบเดินทางที่ยังไม่เต็ม</span></div>
      <div><b>${s.minD ? "฿" + fmt(s.minD.d.price) : "-"}</b><span>ไฟไหม้ถูกที่สุด</span></div><div><b>${s.maxD ? "−" + s.maxD.d.discount + "%" : "-"}</b><span>ลดสูงสุด</span></div></div>

    <section class="sec">${secHead("เปลี่ยนไปล่าสุด", `<button class="lnk" data-modal="update">รายละเอียดการอัปเดต</button>`)}
      <p class="mute" style="font-size:14px;margin-bottom:var(--s4)">ตรวจข้อมูลล่าสุด <b class="mono" style="color:var(--ink)">${S.updated ? esc(new Date(S.updated).toLocaleString("th-TH", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })) : "-"}</b>${lg ? ` · เปลี่ยนแปลงล่าสุด <b class="mono" style="color:var(--ink)">${esc(new Date(lg.ts).toLocaleString("th-TH", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }))}</b>` : ""}</p>
      ${!lg ? '<p class="mute">ยังไม่มีบันทึกการเปลี่ยนแปลง จะแสดงเมื่อมีการอัปเดตรอบถัดไป</p>' : lg.first ? `<p>ชุดข้อมูลแรก: ${fmt(lg.totals.programs)} โปรแกรม · ${fmt(lg.totals.departures)} รอบเดินทาง (ยังไม่มีรอบก่อนหน้าให้เทียบ)</p>` : `
      <div class="counts">${TF.update.parts(c).map(x => `<span>${esc(x.replace(/([+−]?[\d,]+)$/, "")).trim()} <b>${esc(x.match(/([+−]?[\d,]+)$/)[1])}</b></span>`).join("") || "<span>ไม่มีการเปลี่ยนแปลงในรอบล่าสุด</span>"}</div>
      <div class="twocol"><div><h3 class="label" style="margin-bottom:6px">ราคาลดมากสุดในรอบนี้</h3>${(sm.price_drops || []).length ? `<ul class="list-plain">${sm.price_drops.slice(0, 5).map(x => `<li><span><a href="${esc(lnk(x))}"${ext(x)}>${esc(x.title)}</a><br><span class="mute" style="font-size:12.5px">${esc(u.dshort(x.start))} · ${esc(x.source)}</span></span><span class="v"><s>${fmt(x.was)}</s>${fmt(x.now)}</span></li>`).join("")}</ul>` : '<p class="mute">ไม่มี</p>'}</div>
        <div><h3 class="label" style="margin-bottom:6px">โปรแกรมใหม่</h3>${(sm.programs_new || []).length ? `<ul class="list-plain">${sm.programs_new.slice(0, 5).map(x => `<li><span><a href="${esc(lnk(x))}"${ext(x)}>${esc(x.title)}</a><br><span class="mute" style="font-size:12.5px">${esc(x.country)} · ${esc(x.source)}</span></span><span class="v">${x.price ? fmt(x.price) : ""}</span></li>`).join("")}</ul>` : '<p class="mute">ไม่มี</p>'}</div></div>`}
    </section>

    <section class="sec">${secHead("สำรวจตามประเทศ", `<a class="lnk" href="#tours">ดูทัวร์ทั้งหมด</a>`)}<div class="dest">${dest.map(([r, a]) => `<div class="reg"><h3>${esc(r)}</h3>${a.slice(0, 7).map(([k, v]) => `<a href="#tours" data-country="${esc(k)}"><b>${esc(k)}</b><span>${v.n} โปรแกรม · เริ่ม ${fmt(v.min)}</span></a>`).join("")}</div>`).join("")}</div></section>

    ${pk.length ? `<section class="sec">${secHead("Deal ที่คัดตามเกณฑ์", `<button class="lnk" data-modal="rank">เกณฑ์จัดอันดับ</button>`)}<div class="picks">${pk.map(([p, d]) => { const parts = R.PARTS.map((x, i) => [x[1], d.sp[i], x[2]]).sort((a, b) => b[1] / b[2] - a[1] / a[2]).slice(0, 3); return `<article class="pick"><span class="label">${esc(p.country)} · ${esc(p.source)}</span>
      <h3 class="h3"><a href="${V.href.dep(p.key, d.start)}">${esc(p.title)}</a></h3><div class="mute" style="font-size:13px">${esc(u.dshort(d.start))} · ${p.days ? p.days + " วัน" : ""} · อีก ${d.days_left} วัน</div>
      <div class="fig"><b>฿${fmt(d.price)}</b>${d.price_old ? `<s>${fmt(d.price_old)}</s><em>−${d.discount}%</em>` : ""}</div>
      <ul class="why">${parts.map(x => `<li><span>${esc(x[0])}</span><span>${x[1]}/${x[2]}</span></li>`).join("")}<li><span><b>Deal Score</b></span><span><b>${d.rank}/100</b></span></li></ul></article>`; }).join("")}</div></section>` : ""}

    <section class="sec">${secHead("แหล่งข้อมูล", `<a class="lnk" href="#sources">ดูความครอบคลุมและข้อจำกัด</a>`)}
      <div class="tw"><table><tr><th>เว็บ</th><th class="r">โปรแกรม</th><th class="r">ไฟไหม้</th><th class="pl">สถานะ</th></tr>${srcs.map(([k, v]) => `<tr><td>${esc(V.srcName(k))}</td><td class="r mono">${fmt(v.programs)}</td><td class="r mono">${fmt(v.fire)}</td><td class="pl">${v.ok ? '<span class="mk ok">ปกติ</span>' : v.stale ? '<span class="mk warn">ใช้ข้อมูลรอบก่อน</span>' : '<span class="mk bad">ผิดพลาด</span>'}</td></tr>`).join("")}</table></div></section></div>`;
    V.footer();
  };
})();
