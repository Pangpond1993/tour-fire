/* TOUR FIRE — 99 app: Application Shell (router, events, orchestration) */
(function () {
  const S = TF.S, u = TF.u, V = TF.views, SE = TF.search, $ = u.$;
  let loaded = false, io = null;
  const ROUTES = { "": "home", tours: "tours", deals: "deals", calendar: "calendar", compare: "compare", favorites: "favorites", sources: "sources", admin: "admin", alerts: "favorites", status: "sources" };
  function route() {
    const h = location.hash.replace(/^#/, ""); S.route = {};
    if (h.startsWith("t.")) { S.view = "program"; S.route.key = decodeURIComponent(h.slice(2)); }
    else if (h.startsWith("d.")) { const r = h.slice(2), i = r.indexOf("."); S.view = "departure"; S.route.date = r.slice(0, i); S.route.key = decodeURIComponent(r.slice(i + 1)); }
    else S.view = ROUTES[h] || "home";
  }
  function observe() {
    if (io) io.disconnect(); const s = $("#sentinel"); if (!s || !window.IntersectionObserver) return;
    io = new IntersectionObserver(es => { if (es[0].isIntersecting) more(); }, { rootMargin: "600px" }); io.observe(s);
  }
  function more() {
    const rows = V._rows || [], from = S.shown; if (from >= rows.length) return; S.shown += 20;
    const b = $("#more"), s = $("#sentinel"), box = $("#list .rows"); if (!b || !box) return;
    box.insertAdjacentHTML("beforeend", rows.slice(from, S.shown).map(([p, d]) => V.row(p, d)).join(""));
    if (S.shown >= rows.length) { b.remove(); s && s.remove(); } else b.textContent = `แสดงเพิ่ม (เหลืออีก ${u.fmt(rows.length - S.shown)})`;
  }
  const reset = () => { S.shown = 20; V.update_tours(); };
  function chrome() { V.header(); V.tray(); }
  function render() {
    const main = $("#main");
    if (!S.D.programs.length && S.view !== "admin") { main.innerHTML = S.mode === "offline" ? V.error("ยังไม่มีข้อมูลให้แสดง", S.modeNote || "ติดต่อแหล่งข้อมูลไม่ได้", '<button class="btn pri" id="retry">ลองใหม่</button><a class="btn" href="#sources">ดูสถานะระบบ</a>') : V.loading(); V.footer(); return; }
    if (!loaded && S.D.programs.length) { loaded = true; TF.cmp.load(); }
    const v = S.view; if (v === "home") V.home(); else if (v === "tours") V.tours(); else if (v === "program") V.program(S.route.key); else if (v === "departure") V.departure(S.route.key, S.route.date);
    else V[v](); document.body.dataset.view = v;
  }
  TF.app = {
    observe,
    rerender(light) {
      if (light) { V.statusChip(); TF.update.btn(); return; }
      const y = window.scrollY; route(); chrome(); render(); V.footer(); if (S._scroll) { window.scrollTo(0, 0); S._scroll = false; } else window.scrollTo(0, y);
    },
    init() {
      const th = u.store.get("tf.theme", null); if (th) document.documentElement.dataset.theme = th;
      route(); chrome(); render(); TF.data.init();
      addEventListener("hashchange", () => { S._scroll = true; $("#menusheet") && ($("#menusheet").hidden = true); TF.app.rerender(); });
      setInterval(() => { V.statusChip(); TF.update.btn(); }, 1000);
    }
  };
  /* ---------------- events ---------------- */
  const F = () => S.F, deb = u.debounce(() => reset(), 160);
  document.addEventListener("input", e => { const t = e.target; if (t.id === "q") { F().q = t.value.trim(); deb(); } else if (t.id === "pmax") { F().pmax = t.value; deb(); } });
  document.addEventListener("submit", e => {
    e.preventDefault(); const t = e.target;
    if (t.id === "hsearch") { const f = F(); f.q = $("#hq").value.trim(); f.from = $("#hfrom").value; f.to = $("#hto").value; f.pmax = $("#hmax").value; S.shown = 20; location.hash = "#tours"; }
  });
  document.addEventListener("change", e => {
    const t = e.target, f = F();
    if (t.id === "from") { f.from = t.value; if (f.to && f.from > f.to) f.to = f.from; reset(); } else if (t.id === "to") { f.to = t.value; if (f.from && f.to < f.from) f.from = f.to; reset(); }
    else if (t.id === "sort") { f.sort = t.value; reset(); }
    else if (t.closest && t.closest("#facets")) {
      const set = (S_, k, on) => on ? S_.add(k) : S_.delete(k);
      if (t.dataset.c != null) set(f.country, t.dataset.c, t.checked); else if (t.dataset.city != null) set(f.city, t.dataset.city, t.checked); else if (t.dataset.air != null) set(f.airline, t.dataset.air, t.checked); else if (t.dataset.s != null) set(f.source, t.dataset.s, t.checked);
      else if (t.id === "ofire") f.fire = t.checked; else if (t.id === "odirect") f.direct = t.checked; else if (t.id === "onoshop") f.noshop = t.checked;
      else if (t.id === "pmin") f.pmin = t.value; else if (t.id === "pmax2") { f.pmax = t.value; const m = $("#pmax"); if (m) m.value = t.value; }
      reset();
    } else if (t.id === "desk") { if (t.checked) TF.notify.enableDesktop().then(ok => { if (!ok) t.checked = false; }); else { const c = TF.notify.cfg(); c.desktop = false; TF.notify.save(c); } }
  });
  function clearFilter(k) {
    const f = F();
    if (k === "*") { Object.assign(f, TF.defaultF()); const q = $("#q"); if (q) q.value = ""; }
    else if (k === "date") { f.from = f.to = ""; } else if (k.startsWith("c:")) f.country.delete(k.slice(2)); else if (k.startsWith("city:")) f.city.delete(k.slice(5)); else if (k.startsWith("air:")) f.airline.delete(k.slice(4)); else if (k.startsWith("s:")) f.source.delete(k.slice(2));
    else if (k === "price") f.pmin = f.pmax = ""; else if (k === "disc") f.dmin = 0; else if (k === "days") f.days = ""; else if (k === "nights") f.nights = ""; else if (k === "seat") f.seat = ""; else if (k === "direct") f.direct = false; else if (k === "noshop") f.noshop = false; else if (k === "badge") f.badge = ""; else if (k === "fireoff") f.fire = true;
    if (S.view === "tours") reset(); else TF.app.rerender();
  }
  function syncButtons(key) {
    const fav = TF.fav.has(key), inC = TF.cmp.has(key);
    for (const el of u.$$(`.row[data-k="${CSS.escape(key)}"]`)) {
      const f = el.querySelector("[data-fav]"), c = el.querySelector("[data-cmp]");
      if (f) { f.classList.toggle("on", fav); f.setAttribute("aria-pressed", fav); f.innerHTML = TF.ic("heart", fav ? "fill" : ""); f.setAttribute("aria-label", fav ? "เอาออกจากรายการโปรด" : "บันทึกรายการโปรด"); }
      if (c) { c.classList.toggle("on", inC); c.setAttribute("aria-pressed", inC); c.innerHTML = TF.ic(inC ? "check" : "compare"); }
    }
  }
  document.addEventListener("click", e => {
    const t = e.target, b = t.closest("button, a"), f = F();
    if (!b) { if (!t.closest(".pop,#statbtn")) $("#pop") && $("#pop").classList.remove("on"); return; }
    if (b.id === "statbtn") { const o = $("#pop").classList.toggle("on"); b.setAttribute("aria-expanded", o); return; }
    if (!b.closest(".pop") && $("#pop")) $("#pop").classList.remove("on");
    if (b.id === "themebtn") { const cur = document.documentElement.dataset.theme, dark = cur ? cur === "dark" : matchMedia("(prefers-color-scheme:dark)").matches, n = dark ? "light" : "dark"; document.documentElement.dataset.theme = n; u.store.set("tf.theme", n); return; }
    if (b.id === "menubtn") { const m = $("#menusheet"); m.hidden = !m.hidden; return; }
    if (b.id === "updbtn") { TF.update.run(); return; }
    if (b.id === "retry") { TF.data.init(); return; }
    if (b.id === "more") { more(); return; }
    if (b.id === "fab") { $("#fcol").classList.add("on"); $("#scrim").classList.add("on"); return; }
    if (b.id === "sdone") { $("#fcol").classList.remove("on"); $("#scrim").classList.remove("on"); return; }
    if (b.dataset.country && b.tagName === "A") { f.country = new Set([b.dataset.country]); f.from = f.to = ""; S.shown = 20; return; }
    if (b.dataset.pi != null) { const [, s, en] = V._presets[+b.dataset.pi]; f.from = s; f.to = en; reset(); return; }
    if (b.dataset.rm) { clearFilter(b.dataset.rm); return; }
    if (b.dataset.badge != null) { f.badge = b.dataset.badge; reset(); return; }
    if (b.dataset.dealall) { Object.assign(f, TF.defaultF()); f.badge = b.dataset.dealall; S.shown = 20; location.hash = "#tours"; return; }
    if (b.dataset.clr) { f[b.dataset.clr].clear(); reset(); return; }
    if (b.dataset.more) { if (b.dataset.more === "cities") S.showCities = !S.showCities; else S.showAir = !S.showAir; V.facets(); return; }
    if (b.dataset.m != null) { f.dmin = +b.dataset.m; reset(); return; }
    if (b.dataset.d != null) { f.days = b.dataset.d; reset(); return; }
    if (b.dataset.n != null) { f.nights = b.dataset.n; reset(); return; }
    if (b.dataset.seat != null) { f.seat = b.dataset.seat; reset(); return; }
    if (b.dataset.pa != null) { const same = f.pmin === b.dataset.pa && f.pmax === b.dataset.pb; f.pmin = same ? "" : b.dataset.pa; f.pmax = same ? "" : b.dataset.pb; const m = $("#pmax"); if (m) m.value = f.pmax; reset(); return; }
    if (b.dataset.modal) { V.modal(b.dataset.modal); return; }
    if (b.dataset.close != null) { $("#modal").classList.remove("on"); return; }
    /* แถวดีล */
    const row = b.closest(".row"), key = row && row.dataset.k, p = key && S.byKey.get(key);
    if (b.dataset.fav != null && p) { const on = TF.fav.toggle(p); u.toast(on ? "บันทึกแล้ว — จะแจ้งเมื่อราคาเปลี่ยน (ขณะเปิดหน้านี้)" : "เอาออกจากรายการโปรดแล้ว", 3500); if (S.view === "favorites") V.favorites(); else syncButtons(key); chrome(); return; }
    if (b.dataset.cmp != null && p) { TF.cmp.toggle(key); syncButtons(key); chrome(); return; }
    /* หน้ารายละเอียด */
    if (b.dataset.favP) { const pp = S.byKey.get(b.dataset.favP); if (pp) { TF.fav.toggle(pp); chrome(); S.view === "departure" ? V.departure(S.route.key, S.route.date) : V.program(S.route.key); } return; }
    if (b.dataset.cmpP) { TF.cmp.toggle(b.dataset.cmpP); chrome(); S.view === "departure" ? V.departure(S.route.key, S.route.date) : V.program(S.route.key); return; }
    if (b.dataset.cmpmatch) { const pp = S.byKey.get(b.dataset.cmpmatch); for (const m of TF.cmp.matchesOf(pp).slice(0, TF.cmp.MAX - 1)) if (!TF.cmp.has(m.key) && S.cmp.length < TF.cmp.MAX) TF.cmp.toggle(m.key); if (!TF.cmp.has(pp.key)) TF.cmp.toggle(pp.key); location.hash = "#compare"; return; }
    /* ปฏิทิน */
    if (b.dataset.cal != null) { const d = +b.dataset.cal; if (d === 0) S.cal.y = null; else { S.cal.m += d; if (S.cal.m < 0) { S.cal.m = 11; S.cal.y--; } if (S.cal.m > 11) { S.cal.m = 0; S.cal.y++; } } V.calendar(); return; }
    if (b.dataset.calm) { const [y, m] = b.dataset.calm.split("-").map(Number); S.cal.y = y; S.cal.m = m; V.calendar(); return; }
    if (b.dataset.day) { const d = b.dataset.day; if (!f.from || (f.from && f.to && f.from !== f.to) || d < f.from) { f.from = f.to = d; } else f.to = d; V.calendar(); return; }
    /* เปรียบเทียบ / โปรด / แจ้งเตือน */
    if (b.dataset.uncmp) { TF.cmp.toggle(b.dataset.uncmp); chrome(); if (S.view === "compare") V.compare(); else syncButtons(b.dataset.uncmp); return; }
    if (b.dataset.clrcmp != null) { TF.cmp.clear(); chrome(); V.compare(); return; }
    if (b.dataset.addcmp) { TF.cmp.toggle(b.dataset.addcmp); chrome(); V.compare(); return; }
    if (b.dataset.cmpfav != null) { for (const k of Object.keys(TF.fav.all())) if (S.byKey.has(k) && !TF.cmp.has(k) && S.cmp.length < TF.cmp.MAX) TF.cmp.toggle(k); location.hash = "#compare"; return; }
    if (b.dataset.unfav) { const pp = S.byKey.get(b.dataset.unfav); if (pp) TF.fav.toggle(pp); else { const a = TF.fav.all(); delete a[b.dataset.unfav]; u.store.set("tf.fav", a); } chrome(); V.favorites(); return; }
    if (b.dataset.watch) { const c = TF.notify.cfg(), i = c.watch.indexOf(b.dataset.watch); i >= 0 ? c.watch.splice(i, 1) : c.watch.push(b.dataset.watch); TF.notify.save(c); V.favorites(); return; }
    if (b.dataset.clrlog != null) { TF.notify.clearLog(); V.favorites(); return; }
  });
  document.addEventListener("click", e => { if (e.target.id === "scrim") { $("#fcol") && $("#fcol").classList.remove("on"); e.target.classList.remove("on"); } });
  $("#modal").addEventListener("click", e => { if (e.target.id === "modal") $("#modal").classList.remove("on"); });
  document.addEventListener("keydown", e => { if (e.key === "Escape") { $("#modal").classList.remove("on"); $("#pop") && $("#pop").classList.remove("on"); $("#fcol") && $("#fcol").classList.remove("on"); $("#scrim").classList.remove("on"); } });
  addEventListener("DOMContentLoaded", TF.app.init); if (document.readyState !== "loading") TF.app.init();
})();
