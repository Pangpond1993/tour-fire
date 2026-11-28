/* TOUR FIRE — 10 ui: ส่วนประกอบร่วม (masthead, แถวดีล, ป้ายขาออก, เส้นเวลารอบเดินทาง, สถานะ, footer) */
(function () {
  const S = TF.S, u = TF.u, esc = u.esc, fmt = u.fmt, R = TF.rank, ic = TF.ic;
  const MODES = {
    live: ["LIVE", "เชื่อมต่อและรับข้อมูลสดอยู่จริง"], cached: ["ไม่สด", "ได้ข้อมูลแล้วแต่ขาดการเชื่อมต่อสดชั่วคราว"], snapshot: ["สแนปช็อต", "ข้อมูลคงที่ ณ เวลาที่บันทึก ไม่อัปเดตเอง"],
    offline: ["ออฟไลน์", "ไม่มีข้อมูลให้แสดง"], connecting: ["กำลังเชื่อมต่อ", "กำลังโหลดข้อมูล"]
  };
  const ago = s => { const a = Math.max(0, Math.round((Date.now() - new Date(s)) / 1000)); return a < 60 ? a + " วินาที" : a < 3600 ? Math.round(a / 60) + " นาที" : Math.round(a / 3600) + " ชั่วโมง"; };
  const V = TF.views = { MODES, ago };
  /* ---------- เส้นทาง ---------- */
  V.href = { tour: k => "#t." + encodeURIComponent(k), dep: (k, d) => "#d." + d + "." + encodeURIComponent(k) };
  /* ---------- ข้อมูลที่ใช้ซ้ำ ---------- */
  V.open = p => p._deps.filter(d => d.seat !== "full");
  V.seat = d => d.seats_left != null && d.seats_left > 0 && d.seats_left < 99 ? { t: "เหลือ " + d.seats_left, lo: d.seats_left <= 5 } : ({ available: { t: "ว่าง" }, low: { t: "เหลือน้อย", lo: 1 }, almost_full: { t: "ใกล้เต็ม", lo: 1 }, full: { t: "เต็ม" } }[d.seat] || { t: "-" });
  V.dparts = s => { const d = u.pd(s); return { wd: u.WD[d.getDay()], d: String(d.getDate()).padStart(2, "0"), m: u.MON[d.getMonth()], y: String(d.getFullYear() + 543) }; };
  V.mk = code => { const b = R.BADGES[code]; return b ? `<span class="mk ${b.tone}" title="${esc(b.tip)}">${esc(b.label)}</span>` : ""; };
  V.marks = ds => { const set = new Set(ds.flatMap(d => d.badges || [])), order = ["recommended", "cheapest", "biggest_discount", "best_value", "last_minute", "almost_full", "price_check"]; return (ds.some(d => d.fire) ? '<span class="mk fire" title="ลด ≥20% และออกเดินทางใน 60 วัน (หรือเว็บต้นทางติดป้ายไฟไหม้และลด ≥10%)">ไฟไหม้</span>' : "") + order.filter(b => set.has(b)).slice(0, 3).map(V.mk).join(""); };
  V.srcLink = (p, label) => `<a class="lnk" href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">${label || "ดูที่ " + esc(p.source)} ${ic("ext")}</a>`;
  /* ---------- เส้นเวลารอบเดินทาง: แต่ละแท่ง = 1 รอบ ตำแหน่ง = ออกเดินทางอีกกี่วัน ความสูง = ยิ่งถูกยิ่งสูง ---------- */
  V.ticks = (p, hi) => {
    const ds = V.open(p); if (ds.length < 2) return ""; const H = Math.min(240, Math.max(90, Math.max(...ds.map(d => d.days_left)) + 6)), W = 400, mn = Math.min(...ds.map(d => d.price)), mx = Math.max(...ds.map(d => d.price)), x = n => 6 + n / H * (W - 12);
    const t = u.today(), labs = []; for (let k = 0; k < 9; k++) { const m = new Date(t.getFullYear(), t.getMonth() + k, 1), n = Math.round((m - t) / 864e5); if (n > H) break; if (n >= 0) labs.push([n, u.MON[m.getMonth()]]); }
    return `<svg class="tl" viewBox="0 0 ${W} 46" role="img" aria-label="เส้นเวลา ${ds.length} รอบเดินทาง ภายใน ${H} วัน"><line class="ax" x1="0" y1="32" x2="${W}" y2="32"/>${labs.map(([n, m]) => `<text x="${x(n)}" y="44">${m}</text><line class="ax" x1="${x(n)}" y1="32" x2="${x(n)}" y2="35"/>`).join("")}<text x="2" y="44" style="display:none"></text>
      ${ds.map(d => { const h = 6 + (mx === mn ? 0.5 : 1 - (d.price - mn) / (mx - mn)) * 22; return `<a href="${V.href.dep(p.key, d.start)}"><title>${esc(u.dshort(d.start))} · ฿${fmt(d.price)}${d.discount ? " · ลด " + d.discount + "%" : ""}</title><rect class="${d.fire ? "f" : ""}" x="${x(d.days_left) - 2}" y="${32 - h}" width="4" height="${h}"/></a>`; }).join("")}</svg>`;
  };
  /* ---------- แถวดีล ---------- */
  V.row = function (p, ds, o) {
    o = o || {}; ds = ds.slice().sort((a, b) => a.start < b.start ? -1 : a.start > b.start ? 1 : a.price - b.price);
    const next = ds[0], byDisc = S.F.sort === "disc" && S.view === "tours", best = byDisc ? ds.reduce((a, d) => d.discount > a.discount || (d.discount === a.discount && d.price < a.price) ? d : a) : ds.reduce((a, d) => d.price < a.price ? d : a);
    const dp = V.dparts(next.start), seat = V.seat(next), fav = TF.fav.has(p.key), inC = TF.cmp.has(p.key);
    return `<article class="row" data-k="${esc(p.key)}">
      <a class="dt" href="${V.href.dep(p.key, next.start)}" title="ดูรอบ ${esc(u.dfull(next.start))}"><b>${dp.d} ${dp.m}</b><span>${dp.wd}. · อีก ${next.days_left} วัน</span></a>
      <div class="bd">${p.thumb ? `<a class="thm" href="${V.href.tour(p.key)}" tabindex="-1" aria-hidden="true"><img src="${esc(p.thumb)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.parentNode.remove()"></a>` : ""}<div class="kick"><b>${esc(p.country)}</b>${p.destination && p.destination !== p.country ? `<span>${esc(p.destination)}</span>` : ""}<span>${esc(p.source)}</span></div>
        <h3 class="ti"><a href="${V.href.tour(p.key)}">${esc(p.title || p.code || p.id)}</a></h3>
        <div class="meta">${p.days ? `<span>${p.days} วัน${p.nights ? " " + p.nights + " คืน" : ""}</span>` : ""}${p._air || p.airline ? `<span>${esc(p._air || p.airline)}${p.direct ? " · บินตรง" : ""}</span>` : p.direct ? "<span>บินตรง</span>" : ""}${p.no_shop ? "<span>ไม่ลงร้าน</span>" : ""}${p.code ? `<span class="mono">${esc(p.code)}</span>` : ""}</div>
        <div class="marks">${V.marks(ds)}</div>${o.noTicks ? "" : V.ticks(p)}</div>
      <div class="seat${seat.lo ? " lo" : ""}"><span class="label">ที่นั่ง</span><b>${esc(seat.t)}</b></div>
      <div class="pr"><div class="l">${best !== next ? "รอบ " + esc(u.dshort(best.start)) : ds.length > 1 ? "เริ่มต้น/ท่าน" : "ราคา/ท่าน"}</div><b>฿${fmt(best.price)}</b>${best.price_old ? `<s>฿${fmt(best.price_old)}</s><span class="off">−${best.discount}%</span>` : ""}</div>
      <div class="acts"><button class="ib${fav ? " on" : ""}" data-fav aria-pressed="${fav}" aria-label="${fav ? "เอาออกจากรายการโปรด" : "บันทึกรายการโปรด"}" title="${fav ? "บันทึกแล้ว" : "บันทึก"}">${ic("heart", fav ? "fill" : "")}</button>
        <button class="ib${inC ? " on" : ""}" data-cmp aria-pressed="${inC}" aria-label="${inC ? "เอาออกจากการเปรียบเทียบ" : "เลือกเปรียบเทียบ"}" title="${inC ? "เลือกเปรียบเทียบแล้ว" : "เปรียบเทียบ"}">${ic(inC ? "check" : "compare")}</button>
        <span class="mute" style="font-size:13px">${V.open(p).length} รอบ · <a class="lnk" href="${V.href.tour(p.key)}">รายละเอียด</a></span>
        <span class="go">${V.srcLink(p)}</span></div></article>`;
  };
  /* ---------- ป้ายขาออก ---------- */
  V.boardRows = n => {
    const c = []; for (const p of S.D.programs) { const ds = V.open(p).filter(d => d.fire); if (ds.length) { const d = ds.reduce((a, x) => x.days_left < a.days_left || (x.days_left === a.days_left && x.price < a.price) ? x : a); c.push([p, d]); } }
    c.sort((a, b) => a[1].days_left - b[1].days_left || (b[1].rank || 0) - (a[1].rank || 0)); return c.slice(0, n);
  };
  V._boardSig = new Map();
  V.board = function (n) {
    const rows = V.boardRows(n || 8), prev = V._boardSig, next = new Map();
    const h = rows.map(([p, d]) => { const k = p.key + "|" + d.start, sig = d.price + "|" + (d.seats_left ?? d.seat); next.set(k, sig); const dp = V.dparts(d.start), st = V.seat(d), flash = prev.size && prev.get(k) !== sig;
      return `<a class="brow${flash ? " flash" : ""}" href="${V.href.dep(p.key, d.start)}"><span class="d">${dp.d} ${dp.m}<small>${dp.wd}. · อีก ${d.days_left} วัน</small></span><span class="t">${esc(p.destination && p.destination !== p.country ? p.destination : p.country)}<small>${[p.destination && p.destination !== p.country ? p.country : "", p.days ? p.days + "ว" + (p.nights ? p.nights + "ค" : "") : "", p.source].filter(Boolean).map(esc).join(" · ")}</small></span><span class="s${st.lo ? " lo" : ""}">${esc(st.t)}</span><span class="p">${fmt(d.price)}</span></a>`; }).join("");
    V._boardSig = next;
    return `<div class="board" aria-label="ป้ายรอบเดินทางที่ออกเร็วที่สุด"><div class="board-h"><b>ออกเดินทางเร็วที่สุด · ไฟไหม้</b><span>${S.updated ? new Date(S.updated).toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" }) : ""}</span></div>${h || '<p style="padding:24px 0;color:var(--board-mute)">ยังไม่มีรอบไฟไหม้ในข้อมูลตอนนี้</p>'}<div class="board-f">ราคาต่อท่าน (บาท) ตามที่เว็บต้นทางแจ้ง · <a href="#tours">ดูทั้งหมด</a></div></div>`;
  };
  /* ---------- masthead / footer / สถานะ ---------- */
  V.header = function () {
    const cur = S.view === "program" || S.view === "departure" ? "tours" : S.view, fav = TF.fav.count(), cm = S.cmp.length;
    const nav = [["", "หน้าแรก", "home"], ["tours", "ค้นหาทัวร์", "tours"], ["deals", "Deal", "deals"], ["calendar", "ปฏิทิน", "calendar"], ["compare", "เปรียบเทียบ", "compare", cm], ["favorites", "รายการโปรด", "favorites", fav], ["sources", "แหล่งข้อมูล", "sources"]];
    u.$("#hdr").innerHTML = `<div class="wrap in"><a class="brand" href="#" aria-label="TOUR FIRE หน้าแรก">${TF.logoMark}TOUR FIRE</a>
      <nav class="nav" aria-label="เมนูหลัก">${nav.map(([h, l, v, n]) => `<a href="#${h}"${cur === v ? ' aria-current="page"' : ""}>${l}${n ? `<sup>${n}</sup>` : ""}</a>`).join("")}</nav><span class="sp"></span>
      <div class="tools" style="position:relative"><button class="upd-btn" id="updbtn" aria-label="อัปเดตข้อมูล">${ic("refresh")}<span>อัปเดต</span></button>
        <button class="live-btn" id="statbtn" aria-expanded="false" aria-haspopup="true"><span class="dot ${S.mode}" id="sdot"></span><span class="lt" id="slab"></span></button><div class="pop" id="pop"></div>
        <button class="ib" id="themebtn" aria-label="สลับธีมสว่าง/มืด" title="สลับธีม">${ic("theme")}</button><button class="ib menu-btn" id="menubtn" aria-label="เมนู">${ic("menu")}</button></div></div>
      <div class="menu-sheet" id="menusheet" hidden><div class="wrap"><nav>${nav.map(([h, l, v, n]) => `<a href="#${h}"${cur === v ? ' aria-current="page"' : ""}>${l}${n ? ` (${n})` : ""}</a>`).join("")}</nav></div></div>`;
    V.statusChip(); TF.update.btn();
  };
  V.statusChip = function () {
    const m = S.mode, el = u.$("#slab"); if (!el) return; let t = MODES[m][0];
    if (m === "live") { const stale = S.updated && (Date.now() - new Date(S.updated)) / 1000 > 3 * S.intervalSec + 180; t = S.running ? "LIVE · กำลังอัปเดต" : "LIVE" + (S.updated ? " · " + ago(S.updated) + "ที่แล้ว" : ""); if (stale) t = "LIVE · ข้อมูลเก่า " + ago(S.updated); }
    else if (m === "snapshot" && S.updated) t = "สแนปช็อต · " + new Date(S.updated).toLocaleString("th-TH", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    else if (m === "cached" && S.updated) t = "ไม่สด · " + ago(S.updated) + "ที่แล้ว";
    el.textContent = t; u.$("#sdot").className = "dot " + m;
    const st = S.D.status || {}, nx = S.nextRun ? Math.max(0, Math.round((new Date(S.nextRun) - Date.now()) / 1000)) : null, lg = TF.update.last();
    u.$("#pop").innerHTML = `<h4>${MODES[m][0]} — ${MODES[m][1]}</h4>${S.modeNote ? `<p>${esc(S.modeNote)}</p>` : ""}
      ${S.updated ? `<div class="kv"><b>ตรวจล่าสุด</b><span>${new Date(S.updated).toLocaleString("th-TH")}</span></div>` : ""}${lg ? `<div class="kv"><b>เปลี่ยนแปลงล่าสุด</b><span>${new Date(lg.ts).toLocaleString("th-TH")}</span></div><p>${esc(TF.update.line(lg))}</p>` : ""}
      ${m === "live" && nx != null ? `<div class="kv"><b>รอบถัดไป</b><span>${nx >= 60 ? Math.ceil(nx / 60) + " นาที" : nx + " วินาที"}</span></div>` : ""}
      ${Object.entries(st).map(([k, v]) => `<div class="kv"><b>${esc(V.srcName ? V.srcName(k) : k)}</b><span>${v.ok ? v.programs + " โปรแกรม" : v.stale ? "ใช้ข้อมูลรอบก่อน" : "ผิดพลาด"}</span></div>`).join("")}
      <p><a class="lnk" href="#sources">รายละเอียดแหล่งข้อมูล</a> · <button class="lnk" data-modal="update">การอัปเดตล่าสุด</button></p>`;
  };
  V.footer = function () {
    u.$("#foot").innerHTML = `<div class="wrap g"><div><h4>TOUR FIRE</h4><p>ที่รวมรอบเดินทางทัวร์ที่ใกล้ออกเดินทางและราคาลดจากหลายเว็บ เพื่อเปรียบเทียบก่อนตัดสินใจ — ไม่ใช่ผู้จำหน่ายทัวร์ ไม่รับจองในระบบ</p></div>
      <div><h4>เมนู</h4><a href="#tours">ค้นหาทัวร์</a><a href="#deals">Deal</a><a href="#calendar">ปฏิทิน</a><a href="#compare">เปรียบเทียบ</a></div>
      <div><h4>ข้อมูล</h4><a href="#sources">แหล่งข้อมูลและคุณภาพ</a><a href="#admin">สำหรับผู้ดูแล</a><button class="lnk" data-modal="rank">เกณฑ์จัดอันดับ</button><button class="lnk" data-modal="update">การอัปเดตล่าสุด</button></div>
      <div><h4>ข้อควรรู้</h4><p>ราคา ที่นั่ง และเงื่อนไขอาจเปลี่ยนได้ทุกเมื่อ โปรดยืนยันกับผู้จัดทัวร์ก่อนจอง ราคาเป็นราคาต่อท่าน (ผู้ใหญ่) ตามที่เว็บต้นทางแสดง</p></div></div>`;
  };
  V.tray = function () {
    const ps = S.cmp.map(k => S.byKey.get(k)).filter(Boolean), t = u.$("#tray");
    t.classList.toggle("on", ps.length > 0 && S.view !== "compare");
    t.innerHTML = ps.length ? `<div class="in"><b style="font-size:13px">เปรียบเทียบ ${ps.length}/${TF.cmp.MAX}</b><div class="its">${ps.map(p => `<span class="it"><span>${esc(p.title).slice(0, 44)}</span><button data-uncmp="${esc(p.key)}" aria-label="เอาออก">${ic("close")}</button></span>`).join("")}</div><a class="btn sm" href="#compare">เปรียบเทียบ ${ic("arrow")}</a></div>` : "";
  };
  /* ---------- สถานะ: loading / empty / error ---------- */
  V.loading = () => `<div class="wrap" aria-busy="true" aria-label="กำลังโหลดข้อมูล"><div class="page-h"><span class="label">กำลังโหลด</span><h1 class="h1">กำลังรวบรวมรอบเดินทาง…</h1></div>${'<div class="sk"><div><i></i><i></i></div><div><i></i><i></i><i></i></div><div><i></i></div></div>'.repeat(5)}</div>`;
  V.empty = (title, text, acts) => `<div class="state"><span class="label">ไม่พบข้อมูล</span><h2>${esc(title)}</h2><p>${esc(text || "")}</p><div class="acts">${acts || ""}</div></div>`;
  V.error = (title, text, acts) => `<div class="wrap"><div class="state"><span class="label" style="color:var(--bad)">เกิดข้อผิดพลาด</span><h2>${esc(title)}</h2><p>${esc(text || "")}</p><div class="acts">${acts || ""}</div></div></div>`;
  V.modal = function (kind) {
    const b = u.$("#modalbox");
    if (kind === "update") b.innerHTML = TF.update.html(); else if (kind === "rank") b.innerHTML = `<div class="top"><h2 class="h2">เกณฑ์จัดอันดับความคุ้มค่า</h2><button class="ib" data-close aria-label="ปิด">${ic("close")}</button></div>${R.howHTML()}`;
    u.$("#modal").classList.add("on"); const f = b.querySelector("button,a"); f && f.focus();
  };
})();
