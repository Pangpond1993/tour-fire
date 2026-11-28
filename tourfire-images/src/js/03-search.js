/* TOUR FIRE — 03 search: Smart Search + Filter Engine + Sort
   ทุกตัวกรองทำงานกับ "รอบเดินทาง" (departure) แล้วโปรแกรมจะแสดงเมื่อมีรอบที่ผ่านทุกเงื่อนไข ราคาที่แสดงคือราคาต้นฉบับของรอบนั้น */
(function () {
  const S = TF.S, u = TF.u;
  /* ---- Smart query: ดึงเงื่อนไขจากข้อความที่พิมพ์ (งบ/จำนวนวัน/ไม่ลงร้าน/บินตรง/ที่นั่ง) ที่เหลือใช้เป็นคำค้น */
  const RULES = [
    { re: /(?:งบ|ไม่เกิน|ต่ำกว่า|under|<=?)\s*([\d,]+)(?:\s*บาท)?/i, apply: (q, m) => { q.pmax = +m[1].replace(/,/g, ""); q.why.push("ราคาไม่เกิน ฿" + u.fmt(q.pmax)); } },
    { re: /(?:เกิน|มากกว่า|ตั้งแต่)\s*([\d,]{4,})(?:\s*บาท)?/i, apply: (q, m) => { q.pmin = +m[1].replace(/,/g, ""); q.why.push("ราคาตั้งแต่ ฿" + u.fmt(q.pmin)); } },
    { re: /(\d{1,2})\s*วัน(?:\s*(\d{1,2})\s*คืน)?/, apply: (q, m) => { q.days = +m[1]; q.why.push(m[1] + " วัน"); if (m[2]) { q.nights = +m[2]; q.why[q.why.length - 1] += " " + m[2] + " คืน"; } } },
    { re: /ไม่ลงร้าน|ไม่เข้าร้าน/, apply: q => { q.noshop = true; q.why.push("ไม่ลงร้าน"); } },
    { re: /บินตรง/, apply: q => { q.direct = true; q.why.push("บินตรง"); } },
    { re: /ใกล้เต็ม|เหลือน้อย|ที่นั่งน้อย/, apply: q => { q.almost = true; q.why.push("ที่นั่งใกล้เต็ม"); } }
  ];
  function parseQuery(raw) {
    const q = { text: "", pmin: null, pmax: null, days: null, nights: null, noshop: false, direct: false, almost: false, why: [] };
    let s = (raw || "").toLowerCase();
    for (const r of RULES) { const m = s.match(r.re); if (m) { r.apply(q, m); s = s.replace(r.re, " "); } }
    q.tokens = s.split(/\s+/).filter(Boolean); q.text = q.tokens.join(" "); return q;
  }
  let PQ = parseQuery(""), PQraw = "";
  const pq = () => { if (PQraw !== S.F.q) { PQraw = S.F.q; PQ = parseQuery(PQraw); } return PQ; };

  /* ---- predicate ระดับรอบ (departure) */
  function depOK(d, F, skip) {
    const Q = pq();
    if (d.seat === "full") return false;
    if (skip !== "date") { if (F.from && d.start < F.from) return false; if (F.to && d.start > F.to) return false; }
    if (skip !== "price") {
      const lo = F.pmin !== "" ? +F.pmin : Q.pmin, hi = F.pmax !== "" ? +F.pmax : Q.pmax;
      if (lo != null && d.price < lo) return false; if (hi != null && d.price > hi) return false;
    }
    if (skip !== "disc" && F.dmin && d.discount < F.dmin) return false;
    if (skip !== "fire" && F.fire && !d.fire) return false;
    if (skip !== "seat") {
      if (F.seat === "low" && !(d.seat === "low" || d.seat === "almost_full" || (d.seats_left != null && d.seats_left <= 9))) return false;
      if (F.seat === "almost" && !(d.seat === "almost_full" || (d.seats_left != null && d.seats_left <= 5))) return false;
      if (Q.almost && !(d.seat === "almost_full" || d.seat === "low" || (d.seats_left != null && d.seats_left <= 9))) return false;
    }
    if (skip !== "badge" && F.badge && !(d.badges && d.badges.includes(F.badge))) return false;
    return true;
  }
  const inRange = (n, rng) => { if (!rng) return true; const [a, b] = rng.split("-").map(Number); return n != null && n >= a && n <= b; };
  /* ---- predicate ระดับโปรแกรม */
  function progOK(p, F, skip) {
    const Q = pq();
    if (skip !== "country" && F.country.size && !F.country.has(p.country)) return false;
    if (skip !== "source" && F.source.size && !F.source.has(p.source)) return false;
    if (skip !== "airline" && F.airline.size && !F.airline.has(p._air)) return false;
    if (skip !== "city" && F.city.size && !F.city.has(p.destination)) return false;
    if (skip !== "days" && F.days && !inRange(p.days, F.days)) return false;
    if (skip !== "nights" && F.nights && !inRange(p.nights, F.nights)) return false;
    if (Q.days != null && p.days !== Q.days) return false; if (Q.nights != null && p.nights !== Q.nights) return false;
    if ((F.direct || Q.direct) && !p.direct) return false;
    if ((F.noshop || Q.noshop) && !p.no_shop) return false;
    for (const t of Q.tokens) if (!p._hay.includes(t)) return false;
    return true;
  }
  /* ---- view: รอบที่ผ่านเงื่อนไขของโปรแกรม (หรือ null) */
  function view(p, skip) {
    const F = S.F; if (!progOK(p, F, skip)) return null;
    const ds = p._deps.filter(d => depOK(d, F, skip)); return ds.length ? ds : null;
  }
  const SORTS = {
    score: ([, a], [, b]) => bestRank(b) - bestRank(a),
    date: ([, a], [, b]) => (a[0].start < b[0].start ? -1 : a[0].start > b[0].start ? 1 : minPrice(a) - minPrice(b)),
    price: ([, a], [, b]) => minPrice(a) - minPrice(b),
    disc: ([, a], [, b]) => maxDisc(b) - maxDisc(a),
    scarce: ([, a], [, b]) => minSeats(a) - minSeats(b)
  };
  const bestRank = ds => ds.reduce((m, d) => Math.max(m, d.rank || 0), 0), minPrice = ds => ds.reduce((m, d) => Math.min(m, d.price), 1e12), maxDisc = ds => ds.reduce((m, d) => Math.max(m, d.discount), 0);
  const minSeats = ds => ds.reduce((m, d) => Math.min(m, d.seats_left != null && d.seats_left < 99 ? d.seats_left : d.seat === "almost_full" ? 4 : d.seat === "low" ? 8 : 99), 99);
  function results() {
    const rows = []; for (const p of S.D.programs) { const ds = view(p); if (ds) rows.push([p, ds]); }
    rows.sort(SORTS[S.F.sort] || SORTS.score); return rows;
  }
  /* ---- facet: นับจำนวนโปรแกรมของแต่ละตัวเลือก โดย "ไม่นับตัวกรองของกลุ่มตัวเอง" */
  function facet(key, fn, multi) {
    const m = new Map();
    for (const p of S.D.programs) { const ds = view(p, key); if (!ds) continue; const v = fn(p, ds); for (const k of (multi ? v : [v])) if (k !== "" && k != null) m.set(k, (m.get(k) || 0) + 1); }
    return m;
  }
  const bucketDays = n => !n ? "" : n <= 3 ? "1-3" : n <= 5 ? "4-5" : n <= 7 ? "6-7" : "8-99";
  const bucketNights = n => n == null ? "" : n <= 2 ? "0-2" : n <= 4 ? "3-4" : n <= 6 ? "5-6" : "7-99";
  /* ---- ปฏิทิน: รวมรอบตามวัน (ใช้ตัวกรองทั้งหมดยกเว้นวันที่) */
  function calendar() {
    const days = new Map(), F = S.F;
    for (const p of S.D.programs) {
      if (!progOK(p, F, "date")) continue;
      for (const d of p._deps) {
        if (!depOK(d, F, "date")) continue;
        let c = days.get(d.start); if (!c) days.set(d.start, c = { n: 0, min: 1e12, fire: 0, scarce: 0, items: [] });
        c.n++; c.min = Math.min(c.min, d.price); if (d.fire) c.fire++; if (d.seat === "almost_full" || (d.seats_left != null && d.seats_left <= 5)) c.scarce++;
        c.items.push([p, d]);
      }
    }
    return days;
  }
  TF.search = { parseQuery, pq, depOK, progOK, view, results, facet, calendar, bucketDays, bucketNights, bestRank, minPrice, maxDisc, SORTS };
})();
