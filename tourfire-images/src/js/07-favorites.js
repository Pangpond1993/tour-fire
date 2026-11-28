/* TOUR FIRE — 07 favorites: เก็บใน localStorage ของเบราว์เซอร์นี้เท่านั้น (ไม่ซิงก์ข้ามอุปกรณ์) พร้อมราคา ณ วันที่บันทึก เพื่อดูการเปลี่ยนแปลงจริง */
(function () {
  const S = TF.S, u = TF.u, KEY = "tf.fav";
  const load = () => u.store.get(KEY, {}) || {};
  TF.fav = {
    all: load,
    has: k => !!load()[k],
    toggle(p) {
      const f = load();
      if (f[p.key]) { delete f[p.key]; u.store.set(KEY, f); return false; }
      const live = p._deps.filter(d => d.seat !== "full"), best = live.length ? Math.min(...live.map(d => d.price)) : null;
      f[p.key] = { key: p.key, title: p.title, source: p.source, country: p.country, savedAt: new Date().toISOString(), price: best, lastSeen: best };
      if (!u.store.set(KEY, f)) u.toast("บันทึกไม่ได้ (เบราว์เซอร์ปิดการเก็บข้อมูล) รายการโปรดจะหายเมื่อปิดหน้านี้");
      return true;
    },
    update(key, patch) { const f = load(); if (f[key]) { Object.assign(f[key], patch); u.store.set(KEY, f); } },
    count: () => Object.keys(load()).length,
    bestNow(p) { const l = p._deps.filter(d => d.seat !== "full"); return l.length ? Math.min(...l.map(d => d.price)) : null; }
  };
})();
