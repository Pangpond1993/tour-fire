/* TOUR FIRE — 02 data: โหลดข้อมูล / สถานะการเชื่อมต่อ / ดัชนี
   โหมดข้อมูล (แยกชัดเจน):  live = เชื่อมต่อเซิร์ฟเวอร์และรับ SSE อยู่จริง | cached = ได้ข้อมูลจากเซิร์ฟเวอร์แล้วแต่ขาดการเชื่อมต่อสด
                          snapshot = ข้อมูลฝัง/ไฟล์คงที่ ไม่อัปเดต | offline = ไม่มีข้อมูลเลย | connecting = กำลังเชื่อมต่อ */
(function () {
  const S = TF.S, u = TF.u;
  const SHELL = document.documentElement.dataset.shell || "standalone";
  function prepare(D) {
    S.byKey = new Map();
    for (const p of D.programs) {
      S.byKey.set(p.key, p);
      p._deps = p.departures.filter(d => !d.dup);                          // รอบซ้ำเหมือนกันทุกช่อง: ซ่อนเฉพาะการแสดงผล (ข้อมูลยังอยู่)
      p._air = u.airline(p.airline);
      p._hay = [p.title, p.country, p.region, p.destination, p._air, p.airline, p.code, p.id, p.highlights, p.perks, (p.hotels || []).join(" "), p.source,
        p.no_shop ? "ไม่ลงร้าน ไม่เข้าร้านรัฐบาล" : "", p.direct ? "บินตรง" : ""].join(" ").toLowerCase();
    }
    D.matches = D.matches || {}; D.quality = D.quality || {}; D.events = D.events || [];
    S.D = D;
  }
  function setData(D, mode, note) {
    const prev = S.D, hadData = prev.programs.length > 0, prevUpdated = S.updated, prevLog = (prev.update_log || [])[0] ? prev.update_log[0].ts : null;
    prepare(D);
    S.updated = D.updated; S.nextRun = D.next_run; S.running = !!D.running;
    if (D.updated && D.next_run) S.intervalSec = Math.max(60, Math.round((new Date(D.next_run) - new Date(D.updated)) / 1000));
    if (mode) { S.mode = mode; S.modeNote = note || ""; }
    TF.notify.onData(hadData ? prev : null, D);
    TF.app.rerender();
    TF.update.onData(hadData, prevUpdated, prevLog);
  }
  async function fetchJSON(url, opts) { const r = await fetch(url, opts); if (!r.ok) throw new Error(r.status); return r.json(); }
  async function loadLive(quiet) {
    try { const j = await fetchJSON("/api/deals", { cache: "no-cache" });
      setData(j, S.sse ? "live" : "cached", S.sse ? "" : "เชื่อมต่อสดยังไม่พร้อม");
    }
    catch (e) { if (!S.D.programs.length) { S.mode = "offline"; S.modeNote = "ติดต่อเซิร์ฟเวอร์ไม่ได้"; } else { S.mode = "cached"; S.modeNote = "ติดต่อเซิร์ฟเวอร์ไม่ได้ ใช้ข้อมูลล่าสุดที่โหลดไว้"; } TF.app.rerender(); }
  }
  function connect() {
    if (!window.EventSource) return;
    const es = new EventSource("/events");
    es.onopen = () => { S.sse = true; if (S.D.programs.length) { S.mode = "live"; S.modeNote = ""; TF.app.rerender(); } };
    es.onmessage = m => { let e; try { e = JSON.parse(m.data); } catch (x) { return; }
      if (e.type === "running") { S.running = true; TF.app.rerender(true); }
      else if (e.type === "update") loadLive(true);
      else if (e.type === "tick") { S.nextRun = e.next_run; S.running = false; TF.app.rerender(true); } };
    es.onerror = () => { S.sse = false; if (S.D.programs.length) { S.mode = "cached"; S.modeNote = "ขาดการเชื่อมต่อสด กำลังเชื่อมต่อใหม่"; TF.app.rerender(true); } };
  }
  /* ---------------- โหมด supabase (Cloudflare Pages + Supabase): ข้อมูลจากฐานข้อมูล, Realtime ผ่าน WebSocket ของ Supabase ---------------- */
  const CFG = window.TF_CONFIG || {};
  const sbOK = () => CFG.supabaseUrl && CFG.supabaseAnonKey && !/YOUR[-_]/i.test(CFG.supabaseUrl + CFG.supabaseAnonKey);
  const sbH = () => ({ apikey: CFG.supabaseAnonKey, Authorization: "Bearer " + CFG.supabaseAnonKey });
  const sbGet = p => fetchJSON(CFG.supabaseUrl.replace(/\/$/, "") + "/rest/v1/" + p, { headers: sbH() });
  let sbPoll = null;
  async function sbLoad(quiet) {
    try {
      const lv = (await sbGet("tf_live?id=eq.1&select=*"))[0];                       // แถวเล็ก: ใช้รู้ว่าเวอร์ชันล่าสุดคืออะไร
      let j;
      if (CFG.useProxy && lv && lv.version) j = await fetchJSON("/api/deals?v=" + lv.version);    // ผ่าน Cloudflare edge cache แยกตามเวอร์ชัน (ไม่เสีย egress ของ Supabase ซ้ำ)
      else { const r = await sbGet("tf_snapshots?select=payload&order=version.desc&limit=1"); j = r[0] && r[0].payload; }
      if (!j || !j.programs) throw new Error("ยังไม่มีข้อมูลในฐานข้อมูล (ตัวดึงข้อมูลยังไม่เคยรัน)");
      if (lv) { j.next_run = lv.next_run; j.running = !!lv.running; if (lv.updated) j.updated = lv.updated; }
      setData(j, S.sse ? "live" : "cached", S.sse ? "" : (S.modeNote || "ยังไม่ได้เชื่อมต่อ Realtime"));

    } catch (e) {
      if (!S.D.programs.length) { S.mode = "offline"; S.modeNote = String(e.message || e).slice(0, 120); } else { S.mode = "cached"; S.modeNote = "ติดต่อฐานข้อมูลไม่ได้ ใช้ข้อมูลล่าสุดที่โหลดไว้"; } TF.app.rerender();
    }
  }
  async function sbCheck() { try { const lv = (await sbGet("tf_live?id=eq.1&select=version,updated,running,next_run"))[0]; if (lv && lv.version !== S.D.version) sbLoad(true); else if (lv) { S.nextRun = lv.next_run; S.updated = lv.updated || S.updated; S.running = !!lv.running; TF.app.rerender(true); } } catch (e) {} }
  function sbStartPolling(note) { S.sse = false; S.modeNote = note; if (S.D.programs.length) S.mode = "cached"; if (!sbPoll) sbPoll = setInterval(sbCheck, 60000); TF.app.rerender(true); }
  function sbRealtime() {
    const sc = document.createElement("script");
    sc.src = "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.js";
    sc.onerror = () => sbStartPolling("โหลดไลบรารี Realtime ไม่ได้ — ตรวจข้อมูลใหม่ทุก 60 วินาที (ไม่ใช่การเชื่อมต่อสด)");
    sc.onload = () => {
      try {
        const cl = window.supabase.createClient(CFG.supabaseUrl, CFG.supabaseAnonKey);
        cl.channel("tf-live").on("postgres_changes", { event: "*", schema: "public", table: "tf_live" }, pl => {
          const n = pl.new || {}; S.running = !!n.running; S.nextRun = n.next_run || S.nextRun;
          if (n.version != null && n.version !== S.D.version) sbLoad(true); else { if (n.updated) S.updated = n.updated; TF.app.rerender(true); }
        }).subscribe(st => {
          if (st === "SUBSCRIBED") { S.sse = true; if (sbPoll) { clearInterval(sbPoll); sbPoll = null; } if (S.D.programs.length) { S.mode = "live"; S.modeNote = ""; } sbCheck(); TF.app.rerender(true); }
          else if (st === "CHANNEL_ERROR" || st === "TIMED_OUT" || st === "CLOSED") sbStartPolling("ขาดการเชื่อมต่อ Realtime — ตรวจข้อมูลใหม่ทุก 60 วินาที");
        });
      } catch (e) { sbStartPolling("เริ่ม Realtime ไม่ได้ — ตรวจข้อมูลใหม่ทุก 60 วินาที"); }
    };
    document.head.appendChild(sc);
  }
  TF.data = {
    SHELL, sb: { ok: sbOK, get: sbGet }, hasHistory: SHELL === "live" || SHELL === "supabase",
    reload: q => (SHELL === "supabase" ? sbLoad(q) : loadLive(q)), check: () => (SHELL === "supabase" ? sbCheck() : loadLive(true)),
    async init() {
      const emb = u.$("#data");
      if (emb) { setData(JSON.parse(emb.textContent), "snapshot", "ข้อมูลฝังในไฟล์นี้ ไม่อัปเดตอัตโนมัติ"); return; }
      if (SHELL === "remote") { try { setData(await fetchJSON(document.documentElement.dataset.src || "deals.json"), "snapshot", "ข้อมูลจากไฟล์สแนปช็อต"); } catch (e) { S.mode = "offline"; S.modeNote = "โหลดไฟล์ข้อมูลไม่สำเร็จ"; TF.app.rerender(); } return; }
      if (SHELL === "supabase") {
        if (!sbOK()) { S.mode = "offline"; S.modeNote = "ยังไม่ได้ตั้งค่า config.js (supabaseUrl / supabaseAnonKey)"; TF.app.rerender(); return; }
        await sbLoad(false); sbRealtime(); setInterval(() => { if (!S.sse) sbCheck(); }, 300000); return;
      }
      await loadLive(false); connect(); setInterval(() => loadLive(true), 180000);
    },
    async history(key, start) {
      try {
        if (SHELL === "live") return await fetchJSON("/api/history?key=" + encodeURIComponent(key) + "&start=" + encodeURIComponent(start));
        if (SHELL === "supabase" && sbOK()) return { points: await sbGet("tf_price_changes?select=ts,price,price_old&key=eq." + encodeURIComponent(key) + "&start=eq." + encodeURIComponent(start) + "&order=ts") };
      } catch (e) {} return null;
    }
  };
})();
