/* TOUR FIRE — 05 compare: เลือกเปรียบเทียบ + จับคู่โปรแกรมคล้ายกันข้ามเว็บ (ผลจับคู่คำนวณที่ pipeline.match_programs และแสดงความมั่นใจ/เหตุผลทุกครั้ง) */
(function () {
  const S = TF.S, u = TF.u;
  const MAX = 4;
  TF.cmp = {
    MAX,
    has: k => S.cmp.includes(k),
    toggle(k) {
      const i = S.cmp.indexOf(k);
      if (i >= 0) S.cmp.splice(i, 1);
      else { if (S.cmp.length >= MAX) { u.toast("เปรียบเทียบได้สูงสุด " + MAX + " โปรแกรม"); return false; } S.cmp.push(k); }
      u.store.set("tf.cmp", S.cmp); return true;
    },
    clear() { S.cmp = []; u.store.set("tf.cmp", S.cmp); },
    load() { S.cmp = (u.store.get("tf.cmp", []) || []).filter(k => S.byKey.has(k)).slice(0, MAX); },
    confLevel: c => c >= 0.7 ? ["h", "ความมั่นใจสูง"] : c >= 0.58 ? ["m", "ความมั่นใจปานกลาง"] : ["l", "ใกล้เคียง (ควรตรวจสอบ)"],
    matchesOf(p) { return ((S.D.matches || {})[p.key] || []).map(m => ({ ...m, p: S.byKey.get(m.key) })).filter(m => m.p); },
    reasons(w) {
      const r = [`ข้อความโปรแกรมคล้ายกัน ${Math.round(w.text * 100)}%`, `ออกเดินทางตรงกัน ${w.shared_dates} วัน`];
      r.push(w.days === 1 ? "จำนวนวันตรงกัน" : w.days === 0 ? "จำนวนวันไม่ตรงกัน" : "ไม่ทราบจำนวนวันของอีกฝั่ง");
      r.push(w.airline === 1 ? "สายการบินตรงกัน" : w.airline === 0 ? "สายการบินต่างกัน" : "ไม่ทราบสายการบินของอีกฝั่ง"); return r;
    },
    /* เปรียบเทียบราคารอบเดียวกันข้ามเว็บ: คืนแถว {start, mine, others:[{src, price, key}]} */
    priceRows(p) {
      const ms = this.matchesOf(p); if (!ms.length) return [];
      const mine = new Map(p._deps.filter(d => d.seat !== "full").map(d => [d.start, d.price])), rows = [];
      for (const [start, price] of mine) {
        const others = [];
        for (const m of ms) { const o = m.p._deps.filter(d => d.start === start && d.seat !== "full"); if (o.length) others.push({ src: m.p.source, price: Math.min(...o.map(d => d.price)), key: m.key, conf: m.conf }); }
        if (others.length) rows.push({ start, mine: price, others });
      }
      return rows.sort((a, b) => a.start < b.start ? -1 : 1).slice(0, 6);
    }
  };
})();
