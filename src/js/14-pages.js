/* TOUR FIRE — 14 pages: Deal · ปฏิทิน · เปรียบเทียบ · รายการโปรด/แจ้งเตือน */
(function () {
  const S = TF.S, u = TF.u, V = TF.views, esc = u.esc, fmt = u.fmt, ic = TF.ic, R = TF.rank, SE = TF.search;
  const head = (label, title, lede) => `<div class="page-h"><span class="label">${label}</span><h1 class="h1">${title}</h1>${lede ? `<p class="lede" style="margin-top:var(--s3)">${lede}</p>` : ""}</div>`;
  /* ---------------- Deal ---------------- */
  const DEALS = [
    ["recommended", "แนะนำ", d => -(d.rank || 0)], ["cheapest", "ถูกที่สุดในกลุ่ม", d => d.price], ["biggest_discount", "ลดมาก", d => -d.discount],
    ["last_minute", "ใกล้วันเดินทาง", d => d.days_left * 1000 - (d.rank || 0)], ["almost_full", "ที่นั่งใกล้เต็ม", d => (d.seats_left != null && d.seats_left < 99 ? d.seats_left : d.seat === "almost_full" ? 4 : 8)], ["best_value", "คุ้มค่า", d => -(d.rank || 0)]
  ];
  V.deals = function () {
    const blocks = DEALS.map(([code, label, key]) => {
      const c = []; for (const p of S.D.programs) { const ds = V.open(p).filter(d => (d.badges || []).includes(code)); if (ds.length) c.push([p, ds.reduce((a, d) => key(d) < key(a) ? d : a)]); }
      c.sort((a, b) => key(a[1]) - key(b[1])); return [code, label, c];
    });
    u.$("#main").innerHTML = `<div class="wrap">${head("Deal ที่คัดตามเกณฑ์", "ดีลที่เข้าเกณฑ์ ไม่ใช่ดีลที่ใครเลือกให้", `ทุกรายการในหน้านี้ถูกคัดด้วยเงื่อนไขตายตัวที่เปิดเผย คำนวณจากข้อมูลจริงของแต่ละรอบเดินทาง เกณฑ์ของแต่ละหัวข้ออยู่ใต้ชื่อหัวข้อ · <button class="lnk" data-modal="rank">อ่านวิธีคิดคะแนนทั้งหมด</button>`)}
      ${blocks.map(([code, label, c]) => `<section class="sec" style="padding-top:var(--s7)"><div class="sec-h"><span class="label">${esc(label)}</span><span class="mono mute" style="font-size:13px">${fmt(c.length)} รายการ</span></div><p class="mute" style="font-size:13.5px;margin:-8px 0 var(--s3)">${esc(R.BADGES[code].tip)}</p>
        ${c.length ? `<div class="rows">${c.slice(0, 6).map(([p, d]) => V.row(p, [d], { noTicks: true })).join("")}</div>${c.length > 6 ? `<p style="margin-top:var(--s4)"><button class="lnk" data-dealall="${code}">ดูทั้ง ${fmt(c.length)} รายการในหน้าค้นหา</button></p>` : ""}` : V.empty("ยังไม่มีรายการในหัวข้อนี้", "ไม่มีรอบเดินทางที่เข้าเกณฑ์ในข้อมูลตอนนี้")}</section>`).join("")}</div>`;
    V.footer();
  };
  /* ---------------- ปฏิทิน ---------------- */
  V.calendar = function () {
    const F = S.F, t = u.today(); if (S.cal.y == null) { S.cal.y = t.getFullYear(); S.cal.m = t.getMonth(); }
    const { y, m } = S.cal, days = SE.calendar(), first = new Date(y, m, 1), n = new Date(y, m + 1, 0).getDate(), lead = first.getDay();
    const mon = []; for (let k = 0; k < 6; k++) { const d = new Date(t.getFullYear(), t.getMonth() + k, 1), key = d.getFullYear() * 12 + d.getMonth(); let cnt = 0, mn = 1e12; for (const [iso, c] of days) { const dd = u.pd(iso); if (dd.getFullYear() * 12 + dd.getMonth() === key) { cnt += c.n; mn = Math.min(mn, c.min); } } mon.push({ y: d.getFullYear(), m: d.getMonth(), cnt, min: mn }); }
    const mx = Math.max(1, ...mon.map(x => x.cnt));
    let cells = u.WD.map(w => `<div class="h">${w}</div>`).join(""); for (let i = 0; i < lead; i++) cells += '<div class="day e"></div>';
    let tot = 0, mmin = 1e12;
    for (let d = 1; d <= n; d++) {
      const iso = u.iso(new Date(y, m, d)), c = days.get(iso), past = new Date(y, m, d) < t, inr = F.from && F.to ? iso >= F.from && iso <= F.to : F.from === iso; if (c) { tot += c.n; mmin = Math.min(mmin, c.min); }
      cells += `<button class="day${c ? " has" : ""}${inr ? " in" : ""}${past ? " past" : ""}" ${c ? `data-day="${iso}"` : "disabled"} aria-label="${d} ${u.MONF[m]}${c ? " ราคาต่ำสุด " + c.min + " บาท " + c.n + " รอบ" : " ไม่มีรอบ"}"><span class="dn">${String(d).padStart(2, "0")}</span>${c ? `<span class="p">${c.min >= 1e4 ? (c.min / 1000).toFixed(c.min % 1000 ? 1 : 0) + "k" : fmt(c.min)}</span><span class="c">${c.n} รอบ</span><span class="m">${c.fire ? '<i title="มีดีลไฟไหม้"></i>' : ""}${c.scarce ? '<i class="a" title="มีรอบที่นั่งใกล้เต็ม"></i>' : ""}</span>` : ""}</button>`;
    }
    const sel = []; if (F.from) for (const [iso, c] of days) if (iso >= F.from && iso <= (F.to || F.from)) for (const [p, d] of c.items) sel.push([p, d]); sel.sort((a, b) => a[1].price - b[1].price);
    u.$("#main").innerHTML = `<div class="wrap">${head("ปฏิทินวันเดินทาง", "เลือกวันออกเดินทางจากราคาจริง", "ตัวเลขในแต่ละวันคือราคาต่ำสุดต่อท่านของรอบที่ออกเดินทางวันนั้น ตามตัวกรองที่ตั้งไว้ในหน้าค้นหา")}
      <div class="sec-h" style="margin-top:0"><span class="label">จำนวนรอบรายเดือน (6 เดือนข้างหน้า)</span></div>
      <div class="mbars">${mon.map(x => `<button data-calm="${x.y}-${x.m}" class="${x.y === y && x.m === m ? "on" : ""}" aria-label="${u.MONF[x.m]} ${x.cnt} รอบ"><b>${x.cnt || ""}</b><i style="height:${Math.max(2, x.cnt / mx * 100)}px"></i></button>`).join("")}</div>
      <div class="mlab">${mon.map(x => `<span>${u.MON[x.m]}${x.min < 1e12 ? `<br><span class="mono">฿${fmt(x.min)}</span>` : ""}</span>`).join("")}</div>
      <div style="display:flex;justify-content:space-between;align-items:center;margin:var(--s6) 0 var(--s3);flex-wrap:wrap;gap:var(--s3)"><div style="display:flex;align-items:center;gap:var(--s2)"><button class="ib" data-cal="-1" aria-label="เดือนก่อน" style="transform:scaleX(-1)">${ic("chevron")}</button><h2 class="h2" style="min-width:190px;text-align:center">${u.MONF[m]} ${y + 543}</h2><button class="ib" data-cal="1" aria-label="เดือนถัดไป">${ic("chevron")}</button><button class="btn sm" data-cal="0">เดือนนี้</button></div><span class="mute" style="font-size:13px">${fmt(tot)} รอบ${tot ? ` · ถูกสุด <b class="mono" style="color:var(--ink)">฿${fmt(mmin)}</b>` : ""}</span></div>
      <div class="cal">${cells}</div><div class="legend"><span><span class="mk fire">มีดีลไฟไหม้</span></span><span><span class="mk warn">มีรอบที่นั่งใกล้เต็ม</span></span><span>แถบเข้ม = ช่วงที่เลือก (คลิกวันเริ่ม แล้วคลิกวันสิ้นสุด)</span>${F.from ? '<button class="lnk" data-rm="date">ล้างช่วงวันที่</button>' : ""}</div>
      ${F.from ? `<section class="dsec"><h2>รอบเดินทาง ${esc(u.dfull(F.from))}${F.to && F.to !== F.from ? " – " + esc(u.dfull(F.to)) : ""} · ${sel.length} รอบ เรียงตามราคา</h2><div class="tw"><table class="dtab"><tr><th>วันที่</th><th>โปรแกรม</th><th>ประเทศ</th><th>ที่นั่ง</th><th class="r">ราคา/ท่าน</th><th>เว็บ</th></tr>${sel.slice(0, 60).map(([p, d]) => `<tr><td class="d"><a href="${V.href.dep(p.key, d.start)}">${d.fire ? '<span class="mk fire" style="margin-right:6px"></span>' : ""}${esc(u.dshort(d.start))}</a></td><td style="white-space:normal;min-width:220px"><a href="${V.href.tour(p.key)}" style="text-decoration:none">${esc(p.title).slice(0, 70)}</a></td><td>${esc(p.country)}</td><td>${esc(V.seat(d).t)}</td><td class="p">฿${fmt(d.price)}${d.discount ? ` <span style="color:var(--fire);font-size:12.5px">−${d.discount}%</span>` : ""}</td><td>${esc(p.source)}</td></tr>`).join("")}</table></div>${sel.length > 60 ? `<p class="mute" style="font-size:13px;margin-top:8px">แสดง 60 จาก ${sel.length} รอบ · <a class="lnk" href="#tours">ดูทั้งหมดในหน้าค้นหา</a></p>` : ""}</section>` : ""}</div>`;
    V.footer();
  };
  /* ---------------- เปรียบเทียบ ---------------- */
  V.compare = function () {
    const ps = S.cmp.map(k => S.byKey.get(k)).filter(Boolean);
    if (!ps.length) { u.$("#main").innerHTML = `<div class="wrap">${head("เปรียบเทียบ", "เปรียบเทียบโปรแกรม")}${V.empty("ยังไม่ได้เลือกโปรแกรม", "กดปุ่มเปรียบเทียบที่แถวทัวร์ เลือกได้สูงสุด " + TF.cmp.MAX + " โปรแกรม", '<a class="btn pri" href="#tours">ไปเลือกทัวร์</a>')}</div>`; V.footer(); return; }
    const live = p => V.open(p), minP = p => live(p).length ? Math.min(...live(p).map(d => d.price)) : null, sc = p => live(p).reduce((m, d) => Math.max(m, d.rank || 0), 0);
    const bestP = Math.min(...ps.map(minP).filter(x => x != null)), bestS = Math.max(...ps.map(sc));
    const row = (l, f, raw) => { const vals = ps.map(f); const diff = new Set(vals.map(v => String(v))).size > 1; return `<tr class="${diff ? "diff" : ""}"><td>${l}</td>${vals.map(v => `<td>${raw ? v : esc(v)}</td>`).join("")}</tr>`; };
    const pairs = []; for (let i = 0; i < ps.length; i++) for (let j = i + 1; j < ps.length; j++) { const m = (S.D.matches[ps[i].key] || []).find(x => x.key === ps[j].key) || (S.D.matches[ps[j].key] || []).find(x => x.key === ps[i].key); pairs.push([ps[i], ps[j], m]); }
    const sug = TF.cmp.matchesOf(ps[0]).filter(m => !S.cmp.includes(m.key)).slice(0, 4);
    u.$("#main").innerHTML = `<div class="wrap">${head("เปรียบเทียบ", "เปรียบเทียบโปรแกรม", "แถวที่เน้นพื้นเหลืองอ่อนคือค่าที่ต่างกัน · ค่าสีเขียวคือดีที่สุดในแถว · ข้อมูลทั้งหมดตามที่เว็บต้นทางแสดง ช่องว่างหมายถึงเว็บไม่ระบุ")}
     <div style="margin-bottom:var(--s4)"><button class="btn sm" data-clrcmp>ล้างการเลือก</button></div>
     <div class="cmp"><table><tr><th></th>${ps.map(p => `<th><a href="${V.href.tour(p.key)}" style="text-decoration:none">${esc(p.title).slice(0, 80)}</a><br><button class="lnk" style="font:400 12px var(--sans)" data-uncmp="${esc(p.key)}">เอาออก</button></th>`).join("")}</tr>
      ${row("เว็บต้นทาง", p => p.source)}${row("ประเทศ", p => p.country)}${row("จุดหมาย", p => p.destination || "")}
      ${row("ราคาเริ่มต้น/ท่าน", p => { const v = minP(p); return v == null ? "-" : `<span class="mono ${v === bestP ? "best" : ""}">฿${fmt(v)}</span>`; }, 1)}
      ${row("ราคาเดิม / ส่วนลด", p => { const d = live(p).reduce((a, x) => !a || x.price < a.price ? x : a, null); return d && d.price_old ? `฿${fmt(d.price_old)} (−${d.discount}%)` : "ไม่มีข้อมูลราคาเดิม"; })}
      ${row("ออกเดินทางใกล้สุด", p => live(p).length ? u.dfull(live(p)[0].start) + " (อีก " + live(p)[0].days_left + " วัน)" : "-")}${row("จำนวนรอบ", p => live(p).length + " รอบที่ยังไม่เต็ม")}
      ${row("ระยะเวลา", p => p.days ? p.days + " วัน" + (p.nights ? " " + p.nights + " คืน" : "") : "")}${row("สายการบิน", p => (p.airline || "") + (p.direct ? " · บินตรง" : ""))}
      ${row("โรงแรม", p => (p.hotels || []).slice(0, 2).join(" · "))}${row("ไฮไลท์", p => p.highlights || "")}${row("เงื่อนไข", p => [p.no_shop && !(p.perks || "").includes("ไม่ลงร้าน") ? "ไม่ลงร้าน" : "", p.perks].filter(Boolean).join(" · "))}
      ${row("Deal Score", p => { const v = sc(p); return `<span class="mono ${v === bestS ? "best" : ""}">${v}/100</span>`; }, 1)}${row("รหัสต้นทาง", p => p.id)}${row("ลิงก์ต้นฉบับ", p => `<a class="lnk" href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">เปิดที่ ${esc(p.source)}</a>`, 1)}</table></div>
     <section class="dsec"><h2>ความเหมือนของโปรแกรมที่เลือก</h2>${pairs.length ? pairs.map(([a, b, m]) => { const [c, l] = m ? TF.cmp.confLevel(m.conf) : ["l", "ระบบไม่พบความสัมพันธ์"]; return `<div class="kv" style="padding:10px 0;font-size:14px"><span>${esc(a.source)} ⇄ ${esc(b.source)}<br><span class="mute" style="font-size:12.5px">${m ? esc(TF.cmp.reasons(m.why).join(" · ")) : "อาจเป็นคนละโปรแกรม หรือข้อมูลไม่พอให้จับคู่ โปรดตรวจสอบเอง"}</span></span><span style="text-align:right"><b class="mono">${m ? Math.round(m.conf * 100) + "%" : ""}</b><br><span class="mute" style="font-size:12.5px">${l}</span></span></div>`; }).join("") : '<p class="mute">เลือกอย่างน้อย 2 โปรแกรมเพื่อดูความเหมือน</p>'}</section>
     ${sug.length ? `<section class="dsec"><h2>โปรแกรมที่ระบบพบว่าคล้ายกับ “${esc(ps[0].title).slice(0, 40)}”</h2>${sug.map(m => { const [c, l] = TF.cmp.confLevel(m.conf); return `<div class="kv" style="padding:10px 0;font-size:14px;align-items:center"><span>${esc(m.p.title).slice(0, 64)}<br><span class="mute" style="font-size:12.5px">${esc(m.p.source)} · ${Math.round(m.conf * 100)}% ${l}</span></span><button class="btn sm" data-addcmp="${esc(m.key)}">เพิ่ม</button></div>`; }).join("")}</section>` : ""}</div>`;
    V.footer();
  };
  /* ---------------- รายการโปรด + แจ้งเตือน ---------------- */
  V.favorites = function () {
    const f = Object.values(TF.fav.all()).sort((a, b) => a.savedAt < b.savedAt ? 1 : -1), c = TF.notify.cfg(), log = TF.notify.log(), countries = [...new Set(S.D.programs.map(p => p.country))].sort(), can = !!window.Notification;
    u.$("#main").innerHTML = `<div class="wrap">${head("รายการโปรด", "รายการที่ติดตาม", "เก็บในเบราว์เซอร์เครื่องนี้เท่านั้น แสดงราคาที่บันทึกไว้เทียบกับราคาปัจจุบันจริง")}
     ${f.length ? `<div style="margin-bottom:var(--s4)"><button class="btn sm" data-cmpfav>${ic("compare")}เปรียบเทียบรายการโปรด (สูงสุด ${TF.cmp.MAX})</button></div>` : ""}
     ${f.length ? `<div class="rows">${f.map(x => { const p = S.byKey.get(x.key); if (!p) return `<div class="row" style="grid-template-columns:1fr auto"><div><div class="kick"><b>ไม่พบในข้อมูลล่าสุด</b></div><h3 class="ti">${esc(x.title)}</h3><p class="mute" style="font-size:13px">อาจหมดรอบหรือเว็บต้นทางถอดออก · บันทึกเมื่อ ${esc(new Date(x.savedAt).toLocaleDateString("th-TH"))} ที่ ฿${fmt(x.price)} · ${esc(x.source)}</p></div><button class="btn sm" data-unfav="${esc(x.key)}">ลบออก</button></div>`;
        const now = TF.fav.bestNow(p), diff = x.price != null && now != null ? now - x.price : null, ds = V.open(p);
        return (diff != null ? `<div class="mute" style="font-size:13px;padding-top:var(--s4);border-top:1px solid var(--rule)">บันทึกที่ <b class="mono" style="color:var(--ink)">฿${fmt(x.price)}</b> → ตอนนี้ <b class="mono" style="color:var(--ink)">฿${fmt(now)}</b> · <span class="mk ${diff < 0 ? "ok" : diff > 0 ? "bad" : ""}">${diff === 0 ? "ราคาเท่าเดิม" : (diff < 0 ? "ลดลง ฿" : "เพิ่มขึ้น ฿") + fmt(Math.abs(diff))}</span></div>` : "") + (ds.length ? V.row(p, ds) : `<div class="row" style="grid-template-columns:1fr"><span>${esc(p.title)} — รอบทั้งหมดเต็มหรือผ่านไปแล้ว</span></div>`); }).join("")}</div>`
       : V.empty("ยังไม่มีรายการโปรด", "กดไอคอนหัวใจที่แถวทัวร์เพื่อติดตามราคา ระบบจะเทียบราคาที่บันทึกกับราคาล่าสุดให้", '<a class="btn pri" href="#tours">ไปค้นหาทัวร์</a>')}
     <section class="dsec" style="margin-top:var(--s8)"><h2>แจ้งเตือน</h2><div class="callout">แจ้งเตือนทำงาน <b>เฉพาะตอนเปิดหน้านี้ไว้</b> ยังไม่มีการส่งอีเมล LINE หรือ Push เมื่อปิดเว็บ (ต้องมีบริการฝั่งเซิร์ฟเวอร์เพิ่ม)${S.mode === "snapshot" ? " · โหมดสแนปช็อต: ข้อมูลไม่เปลี่ยน จึงไม่เกิดการแจ้งเตือนใหม่" : ""}</div>
      <div class="kv" style="font-size:14px;padding:9px 0"><span>ราคาลด/ขึ้นของรายการโปรด</span><span class="mk ok">เปิด</span></div><div class="kv" style="font-size:14px;padding:9px 0"><span>ที่นั่งใกล้เต็มของรายการโปรด</span><span class="mk ok">เปิด</span></div><div class="kv" style="font-size:14px;padding:9px 0"><span>ใกล้วันเดินทาง ≤3 วัน</span><span class="mk ok">เปิด</span></div><div class="kv" style="font-size:14px;padding:9px 0"><span>รายการโปรดหายจากข้อมูล</span><span class="mk ok">เปิด</span></div>
      <h3 class="label" style="margin:var(--s5) 0 var(--s2)">ติดตามโปรแกรมใหม่ตามประเทศ</h3><div class="seg" style="width:auto">${countries.map(x => `<button class="${c.watch.includes(x) ? "on" : ""}" data-watch="${esc(x)}">${esc(x)}</button>`).join("")}</div>
      <label class="chk" style="margin-top:var(--s4)"><input type="checkbox" id="desk"${c.desktop ? " checked" : ""}${can ? "" : " disabled"}><span>แจ้งเตือนผ่านเบราว์เซอร์ ${can ? "" : "(ไม่รองรับ)"}</span></label>
      <h3 class="label" style="margin:var(--s6) 0 var(--s2)">ประวัติแจ้งเตือน (${log.length}) ${log.length ? '<button class="lnk" style="font-size:12px;margin-left:8px" data-clrlog>ล้าง</button>' : ""}</h3>
      ${log.length ? log.map(a => `<div class="kv" style="font-size:14px;padding:9px 0"><span><span class="mk ${a.type === "drop" ? "ok" : a.type === "rise" || a.type === "gone" ? "bad" : "warn"}">${TF.notify.TYPE[a.type]}</span> ${esc(a.title)}</span><span class="mono" style="white-space:nowrap">${esc(new Date(a.ts).toLocaleString("th-TH", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }))}</span></div>`).join("") : '<p class="mute">ยังไม่มีการแจ้งเตือน บันทึกรายการโปรดแล้วรอข้อมูลอัปเดต</p>'}</section></div>`;
    V.footer();
  };
})();
