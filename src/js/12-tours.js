/* TOUR FIRE — 12 tours: หน้าค้นหาและกรอง (แถบกรอง + รายการแถวดีล) */
(function () {
  const S = TF.S, u = TF.u, V = TF.views, esc = u.esc, fmt = u.fmt, ic = TF.ic, R = TF.rank, SE = TF.search;
  const chk = (attr, val, label, n, on) => `<label class="chk${n === 0 && !on ? " z" : ""}"><input type="checkbox" data-${attr}="${esc(val)}"${on ? " checked" : ""}><span>${esc(label)}</span><span class="n">${n || 0}</span></label>`;
  V.toursShell = function () {
    const F = S.F;
    u.$("#main").innerHTML = `<div class="wrap"><div class="page-h"><span class="label">ค้นหาและกรอง</span><h1 class="h1">ทัวร์ทั้งหมด</h1></div>
     <form class="sform" id="tsearch" style="margin-top:0;margin-bottom:var(--s5)" role="search"><div class="field"><label for="q">ค้นหา</label><input id="q" value="${esc(F.q)}" placeholder="จุดหมาย เมือง สายการบิน รหัสทัวร์ หรือพิมพ์เป็นประโยค เช่น ไม่ลงร้าน 5 วัน งบ 20000" autocomplete="off"></div>
       <div class="field"><label for="from">ออกเดินทางตั้งแต่</label><input type="date" id="from" value="${esc(F.from)}"></div><div class="field"><label for="to">ถึงวันที่</label><input type="date" id="to" value="${esc(F.to)}"></div><div class="field"><label for="pmax">งบสูงสุด (บาท)</label><input type="number" inputmode="numeric" min="0" step="500" id="pmax" value="${esc(F.pmax)}" placeholder="ไม่จำกัด"></div></form>
     <div class="understood mute" id="understood" style="font-size:13px;margin:-8px 0 var(--s3)"></div><div id="presets" class="quick" style="margin:0 0 var(--s4)"></div>
     <div class="tlayout"><aside class="fcol" id="fcol" aria-label="ตัวกรอง"><div class="shead"><b>ตัวกรอง</b><button class="btn pri sm" id="sdone">ดูผลลัพธ์</button></div><div id="facets"></div></aside>
      <section><div class="tabs" id="dealtabs" role="tablist"></div><div class="resbar"><h2 id="rc"></h2><div style="display:flex;gap:var(--s3);align-items:center"><button class="btn sm only-small" id="fab">${ic("filter")}ตัวกรอง <span id="fabn"></span></button>
        <select class="sel" id="sort" aria-label="เรียงตาม"><option value="score">คะแนนดีล</option><option value="date">ออกเดินทางเร็วสุด</option><option value="price">ราคาถูกสุด</option><option value="disc">ลดมากสุด</option><option value="scarce">ที่นั่งใกล้เต็ม</option></select></div></div>
       <div class="activef" id="active"></div><div id="list"></div></section></div></div>`;
    u.$("#sort").value = S.F.sort;
  };
  V.presets = function () {
    const F = S.F, t = u.today(), a = n => u.iso(u.addDays(t, n)), P = [["ทั้งหมด", "", ""], ["7 วันนี้", a(0), a(7)], ["14 วัน", a(0), a(14)], ["30 วัน", a(0), a(30)]];
    const w = t.getDay(), toSat = (6 - w + 7) % 7; P.push(["สุดสัปดาห์นี้", a(toSat), a(toSat + 1)]);
    for (let k = 0; k < 4; k++) { const d = new Date(t.getFullYear(), t.getMonth() + k, 1); P.push([u.MONF[d.getMonth()], u.iso(d), u.iso(new Date(d.getFullYear(), d.getMonth() + 1, 0))]); }
    for (const h of TF.HOLIDAYS) if (h.to >= u.iso(t)) P.push([h.label, h.from, h.to]);
    V._presets = P;
    const el = u.$("#presets"); if (el) el.innerHTML = '<span class="label" style="align-self:center">ช่วงเวลา</span>' + P.map(([l, s, e], i) => `<button class="lnk${F.from === s && F.to === e ? " cur" : ""}" data-pi="${i}" style="${F.from === s && F.to === e ? "color:var(--ink);font-weight:700;text-decoration:none;border-bottom:2px solid var(--fire)" : ""}">${esc(l)}</button>`).join("");
  };
  V.facets = function () {
    const F = S.F, cc = SE.facet("country", p => p.country), sc = SE.facet("source", p => p.source), ac = SE.facet("airline", p => p._air), cic = SE.facet("city", p => p.destination), dc = SE.facet("days", p => SE.bucketDays(p.days)), nc = SE.facet("nights", p => SE.bucketNights(p.nights));
    const regs = {}; for (const p of S.D.programs) (regs[p.region] ??= new Set()).add(p.country);
    const ro = Object.keys(regs).sort((a, b) => [...regs[b]].reduce((x, c) => x + (cc.get(c) || 0), 0) - [...regs[a]].reduce((x, c) => x + (cc.get(c) || 0), 0));
    const cH = ro.map(r => { const cs = [...regs[r]].filter(c => cc.get(c) || F.country.has(c)).sort((a, b) => (cc.get(b) || 0) - (cc.get(a) || 0)); return cs.length ? `<div class="freg">${esc(r)}</div>` + cs.map(c => chk("c", c, c, cc.get(c), F.country.has(c))).join("") : ""; }).join("");
    const cities = [...cic].sort((a, b) => b[1] - a[1]).slice(0, S.showCities ? 60 : 8), airs = [...ac].sort((a, b) => b[1] - a[1]).slice(0, S.showAir ? 60 : 8);
    const seg = (items, cur, attr) => `<div class="seg">${items.map(([v, l, n]) => `<button class="${cur === v ? "on" : ""}" data-${attr}="${esc(v)}">${esc(l)}${n != null && v ? ` <span class="mono" style="opacity:.6;font-size:11px">${n}</span>` : ""}</button>`).join("")}</div>`;
    const bands = [["≤10,000", "", "10000"], ["10–20k", "10000", "20000"], ["20–40k", "20000", "40000"], ["40k+", "40000", ""]];
    u.$("#facets").innerHTML = `
    <div class="fgrp"><h3>ประเทศ ${F.country.size ? '<button class="lnk" data-clr="country">ล้าง</button>' : ""}</h3>${cH || '<span class="mute" style="font-size:13px">ไม่มีผลตามตัวกรอง</span>'}</div>
    ${cities.length ? `<div class="fgrp"><h3>เมือง / จุดหมาย ${F.city.size ? '<button class="lnk" data-clr="city">ล้าง</button>' : ""}</h3>${cities.map(([c, n]) => chk("city", c, c, n, F.city.has(c))).join("")}${cic.size > 8 ? `<button class="lnk" style="font-size:13px;margin-top:6px" data-more="cities">${S.showCities ? "แสดงน้อยลง" : "แสดงทั้งหมด (" + cic.size + ")"}</button>` : ""}</div>` : ""}
    <div class="fgrp"><h3>ช่วงราคา (บาท/ท่าน)</h3><div class="range"><div class="field"><label for="pmin">ตั้งแต่</label><input id="pmin" type="number" inputmode="numeric" min="0" value="${esc(F.pmin)}"></div><div class="field"><label for="pmax2">ถึง</label><input id="pmax2" type="number" inputmode="numeric" min="0" value="${esc(F.pmax)}"></div></div>
      <div class="seg" style="margin-top:var(--s3)">${bands.map(([l, a, b]) => `<button class="${F.pmin === a && F.pmax === b ? "on" : ""}" data-pa="${a}" data-pb="${b}">${l}</button>`).join("")}</div></div>
    <div class="fgrp"><h3>ส่วนลด</h3>${seg([[0, "ทั้งหมด"], [10, "≥10%"], [20, "≥20%"], [30, "≥30%"], [40, "≥40%"]].map(([v, l]) => [String(v), l]), String(F.dmin), "m")}</div>
    <div class="fgrp"><h3>จำนวนวัน</h3>${seg([["", "ทั้งหมด"], ["1-3", "1–3"], ["4-5", "4–5"], ["6-7", "6–7"], ["8-99", "8+"]].map(([v, l]) => [v, l, dc.get(v)]), F.days, "d")}<h3 style="margin-top:var(--s4)">จำนวนคืน</h3>${seg([["", "ทั้งหมด"], ["0-2", "0–2"], ["3-4", "3–4"], ["5-6", "5–6"], ["7-99", "7+"]].map(([v, l]) => [v, l, nc.get(v)]), F.nights, "n")}</div>
    <div class="fgrp"><h3>สถานะที่นั่ง</h3>${seg([["", "ทั้งหมด"], ["low", "เหลือน้อยขึ้นไป"], ["almost", "ใกล้เต็ม"]], F.seat, "seat")}<p class="mute" style="font-size:12px;margin:8px 0 0">จำนวนที่นั่งจริงมีเฉพาะบางเว็บ ที่เหลือใช้สถานะที่เว็บแสดง</p></div>
    ${airs.length ? `<div class="fgrp"><h3>สายการบิน ${F.airline.size ? '<button class="lnk" data-clr="airline">ล้าง</button>' : ""}</h3>${airs.map(([a, n]) => chk("air", a, a, n, F.airline.has(a))).join("")}${ac.size > 8 ? `<button class="lnk" style="font-size:13px;margin-top:6px" data-more="air">${S.showAir ? "แสดงน้อยลง" : "แสดงทั้งหมด (" + ac.size + ")"}</button>` : ""}</div>` : ""}
    <div class="fgrp"><h3>ตัวเลือก</h3><label class="chk"><input type="checkbox" id="ofire"${F.fire ? " checked" : ""}><span>เฉพาะรอบไฟไหม้ / ลดราคา</span></label><label class="chk"><input type="checkbox" id="odirect"${F.direct ? " checked" : ""}><span>บินตรง</span></label><label class="chk"><input type="checkbox" id="onoshop"${F.noshop ? " checked" : ""}><span>ไม่ลงร้าน</span></label></div>
    <div class="fgrp"><h3>แหล่งข้อมูล ${F.source.size ? '<button class="lnk" data-clr="source">ล้าง</button>' : ""}</h3>${[...new Set(S.D.programs.map(p => p.source))].sort().map(s => chk("s", s, s, sc.get(s), F.source.has(s))).join("")}</div>`;
  };
  V.dealTabs = function () {
    const F = S.F, saved = F.badge, counts = {};
    for (const [c] of R.TABS) { if (!c) continue; F.badge = c; let n = 0; for (const p of S.D.programs) if (SE.view(p, "badge") && p._deps.some(d => SE.depOK(d, F) && d.badges && d.badges.includes(c))) n++; counts[c] = n; } F.badge = saved;
    u.$("#dealtabs").innerHTML = R.TABS.map(([c, l]) => `<button role="tab" aria-selected="${F.badge === c}" class="${F.badge === c ? "on" : ""}" data-badge="${c}" ${c ? `title="${esc(R.BADGES[c].tip)}"` : ""}>${l}${c ? `<sup>${counts[c]}</sup>` : ""}</button>`).join("") + `<button data-modal="rank" style="margin-left:auto;color:var(--marine)">เกณฑ์จัดอันดับ</button>`;
  };
  V.active = function () {
    const F = S.F, Q = SE.pq(), T = [];
    if (F.from || F.to) T.push(["date", `${F.from ? u.dfull(F.from) : "…"} – ${F.to ? u.dfull(F.to) : "…"}`]);
    F.country.forEach(c => T.push(["c:" + c, c])); F.city.forEach(c => T.push(["city:" + c, c])); F.airline.forEach(a => T.push(["air:" + a, a])); F.source.forEach(s => T.push(["s:" + s, s]));
    if (F.pmin !== "" || F.pmax !== "") T.push(["price", `฿${F.pmin ? fmt(F.pmin) : 0} – ${F.pmax ? fmt(F.pmax) : "ไม่จำกัด"}`]);
    if (F.dmin) T.push(["disc", "ลด ≥" + F.dmin + "%"]); if (F.days) T.push(["days", F.days.replace("-99", "+").replace("-", "–") + " วัน"]); if (F.nights) T.push(["nights", F.nights.replace("-99", "+").replace("-", "–") + " คืน"]);
    if (F.seat) T.push(["seat", F.seat === "almost" ? "ใกล้เต็ม" : "เหลือน้อยขึ้นไป"]); if (F.direct) T.push(["direct", "บินตรง"]); if (F.noshop) T.push(["noshop", "ไม่ลงร้าน"]);
    if (F.badge) T.push(["badge", R.BADGES[F.badge].label]); if (!F.fire) T.push(["fireoff", "รวมรอบราคาปกติ"]);
    u.$("#active").innerHTML = T.map(([k, l]) => `<span class="tag">${esc(l)}<button data-rm="${esc(k)}" aria-label="ลบตัวกรอง ${esc(l)}">${ic("close")}</button></span>`).join("") + (T.length > 1 ? '<button class="lnk" style="font-size:13px" data-rm="*">ล้างทั้งหมด</button>' : "");
    u.$("#fabn").textContent = T.length ? `(${T.length})` : "";
    u.$("#understood").innerHTML = Q.why.length ? `ระบบเข้าใจว่า: ${Q.why.map(w => `<b style="color:var(--ink)">${esc(w)}</b>`).join(" · ")}${Q.text ? ` · คำค้น “${esc(Q.text)}”` : ""}` : "";
  };
  V.list = function () {
    const rows = SE.results(); V._rows = rows;
    const nd = rows.reduce((s, [, d]) => s + d.length, 0), cn = new Set(rows.map(([p]) => p.country)).size;
    u.$("#rc").innerHTML = `${fmt(rows.length)} โปรแกรม<small>${fmt(nd)} รอบเดินทาง · ${cn} ประเทศ</small>`;
    u.$("#list").innerHTML = rows.length ? `<div class="rows">${rows.slice(0, S.shown).map(([p, d]) => V.row(p, d)).join("")}</div>${rows.length > S.shown ? `<button class="btn more-row" id="more">แสดงเพิ่ม (เหลืออีก ${fmt(rows.length - S.shown)})</button><div id="sentinel" style="height:1px"></div>` : ""}`
      : V.empty("ไม่พบทัวร์ตามเงื่อนไขนี้", "ลองขยายช่วงวันที่ เพิ่มงบ หรือลดตัวกรองบางข้อ", '<button class="btn pri" data-rm="*">ล้างตัวกรองทั้งหมด</button>');
  };
  V.tours = function () { if (!u.$("#tsearch")) V.toursShell(); V.update_tours(); };
  V.update_tours = function () {
    V.dealTabs(); V.facets(); V.active(); V.list();
    const F = S.F; for (const [id, v] of [["q", F.q], ["from", F.from], ["to", F.to], ["pmax", F.pmax]]) { const el = u.$("#" + id); if (el && el !== document.activeElement && el.value !== v) el.value = v; }
    V.presets(); TF.app.observe();
  };
})();
