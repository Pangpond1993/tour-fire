/* TOUR FIRE — 01 state: สถานะกลางของแอป */
(function () {
  const u = TF.u;
  TF.S = {
    D: { programs: [], events: [], status: {}, matches: {}, quality: {}, version: 0 },
    byKey: new Map(), mode: "connecting", modeNote: "", sse: false, updated: null, nextRun: null, running: false, intervalSec: 600,
    view: "search", shown: 20, open: new Set(), cmp: [], F: null, cal: { y: null, m: null }
  };
  TF.defaultF = () => ({ q: "", from: "", to: "", country: new Set(), source: new Set(), airline: new Set(), city: new Set(), pmin: "", pmax: "", dmin: 0, days: "", nights: "", seat: "",
    fire: true, direct: false, noshop: false, badge: "", sort: "score", holiday: "" });
  TF.S.F = TF.defaultF();
  /* วันหยุดที่เป็นข้อมูลจริงตามปฏิทินราชการ (ปรับปีได้) — ใช้เป็นปุ่มลัดช่วงวันที่ */
  TF.HOLIDAYS = [
    { id: "king", label: "วันพ่อ–รัฐธรรมนูญ", from: "2026-12-04", to: "2026-12-10" },
    { id: "ny", label: "ปีใหม่", from: "2026-12-30", to: "2027-01-03" },
    { id: "cny", label: "ตรุษจีน", from: "2027-02-05", to: "2027-02-10" },
    { id: "songkran", label: "สงกรานต์", from: "2027-04-12", to: "2027-04-17" }
  ];
})();
