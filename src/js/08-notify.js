/* TOUR FIRE — 08 notify: แจ้งเตือนในหน้าเว็บ (ทำงานเฉพาะตอนเปิดหน้านี้อยู่) เทียบข้อมูลจริงกับรายการโปรด/ประเทศที่ติดตาม
   ยังไม่มีการแจ้งเตือนเบื้องหลัง (อีเมล/LINE/Push) — ต้องมีบริการฝั่งเซิร์ฟเวอร์เพิ่ม */
(function () {
  const S = TF.S, u = TF.u, LOG = "tf.alerts", CFG = "tf.alertcfg";
  const cfg = () => ({ watch: [], desktop: false, ...(u.store.get(CFG, {}) || {}) });
  const TYPE = { drop: "ราคาลด", rise: "ราคาขึ้น", new: "โปรแกรมใหม่", scarce: "ที่นั่งใกล้เต็ม", expiring: "ใกล้วันเดินทาง", gone: "หายจากรายการ" };
  function push(a) {
    const log = u.store.get(LOG, []) || [];
    if (log.some(x => x.id === a.id)) return false;       // ไม่แจ้งซ้ำเรื่องเดิม
    log.unshift({ ...a, ts: new Date().toISOString() }); u.store.set(LOG, log.slice(0, 60));
    u.toast(TYPE[a.type] + ": " + a.title.slice(0, 60));
    const c = cfg(); if (c.desktop && window.Notification && Notification.permission === "granted") { try { new Notification("TOUR FIRE · " + TYPE[a.type], { body: a.title }); } catch (e) {} }
    return true;
  }
  TF.notify = {
    TYPE, cfg, log: () => u.store.get(LOG, []) || [],
    save(c) { u.store.set(CFG, c); },
    clearLog() { u.store.set(LOG, []); },
    async enableDesktop() {
      if (!window.Notification) { u.toast("เบราว์เซอร์นี้ไม่รองรับการแจ้งเตือน"); return false; }
      const p = await Notification.requestPermission(); const c = cfg(); c.desktop = p === "granted"; this.save(c);
      if (p !== "granted") u.toast("ไม่ได้รับอนุญาตให้แจ้งเตือน"); return c.desktop;
    },
    /* เรียกทุกครั้งที่ข้อมูลเปลี่ยน: prev = ข้อมูลก่อนหน้า (หรือ null ถ้าเพิ่งเปิดหน้า) */
    onData(prev, next) {
      const favs = TF.fav ? TF.fav.all() : {}, byKey = new Map(next.programs.map(p => [p.key, p]));
      for (const f of Object.values(favs)) {
        const p = byKey.get(f.key);
        if (!p) { if (prev) push({ id: "gone:" + f.key, type: "gone", title: f.title, key: f.key }); continue; }
        const live = p.departures.filter(d => d.seat !== "full" && !d.dup); if (!live.length) continue;
        const now = Math.min(...live.map(d => d.price));
        if (f.lastSeen != null && now < f.lastSeen) push({ id: `drop:${f.key}:${now}`, type: "drop", title: `${p.title} · ฿${u.fmt(f.lastSeen)} → ฿${u.fmt(now)}`, key: f.key });
        else if (f.lastSeen != null && now > f.lastSeen) push({ id: `rise:${f.key}:${now}`, type: "rise", title: `${p.title} · ฿${u.fmt(f.lastSeen)} → ฿${u.fmt(now)}`, key: f.key });
        if (f.lastSeen !== now) TF.fav.update(f.key, { lastSeen: now });
        if (live.some(d => d.badges && d.badges.includes("almost_full"))) { const d = live.find(x => x.badges && x.badges.includes("almost_full")); push({ id: `scarce:${f.key}:${d.start}`, type: "scarce", title: `${p.title} · ${u.dshort(d.start)}`, key: f.key }); }
        const soon = live.find(d => d.days_left <= 3); if (soon) push({ id: `exp:${f.key}:${soon.start}`, type: "expiring", title: `${p.title} · ออกเดินทาง ${u.dshort(soon.start)}`, key: f.key });
      }
      const w = cfg().watch;
      if (prev && w.length) { const old = new Set(prev.programs.map(p => p.key)); for (const p of next.programs) if (!old.has(p.key) && w.includes(p.country)) push({ id: "new:" + p.key, type: "new", title: `${p.title} (${p.country})`, key: p.key }); }
    }
  };
})();
