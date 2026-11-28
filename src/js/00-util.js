/* TOUR FIRE — 00 util: ตัวช่วยพื้นฐาน (ไม่มีสถานะแอป) */
window.TF = window.TF || {};
(function () {
  const u = TF.u = {};
  const MON = ["ม.ค.","ก.พ.","มี.ค.","เม.ย.","พ.ค.","มิ.ย.","ก.ค.","ส.ค.","ก.ย.","ต.ค.","พ.ย.","ธ.ค."], WD = ["อา","จ","อ","พ","พฤ","ศ","ส"];
  const MONF = ["มกราคม","กุมภาพันธ์","มีนาคม","เมษายน","พฤษภาคม","มิถุนายน","กรกฎาคม","สิงหาคม","กันยายน","ตุลาคม","พฤศจิกายน","ธันวาคม"];
  u.MON = MON; u.MONF = MONF; u.WD = WD;
  u.$ = (s, r) => (r || document).querySelector(s);
  u.$$ = (s, r) => [...(r || document).querySelectorAll(s)];
  u.esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  u.fmt = n => n == null || n === "" ? "-" : Number(n).toLocaleString("th-TH");
  u.pd = s => new Date(s + "T00:00:00");
  u.iso = d => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  u.today = () => { const d = new Date(); d.setHours(0, 0, 0, 0); return d; };
  u.addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
  u.dshort = s => { const d = u.pd(s); return WD[d.getDay()] + " " + d.getDate() + " " + MON[d.getMonth()]; };
  u.dfull = s => { const d = u.pd(s); return d.getDate() + " " + MON[d.getMonth()] + " " + String(d.getFullYear() + 543).slice(2); };
  u.daysUntil = s => Math.round((u.pd(s) - u.today()) / 864e5);
  u.debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
  u.store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }
  };
  u.toast = (m, ms = 6500) => { const t = document.createElement("div"); t.className = "toastmsg"; t.textContent = m; u.$("#toast").append(t); setTimeout(() => t.remove(), ms); };
  u.hue = s => { let h = 0; for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 360; return h; };
  u.median = a => { if (!a.length) return 0; const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
  /* ชื่อสายการบินเดียวกันสะกดต่างกัน -> ชื่อกลางสำหรับ "กรอง/แสดง" เท่านั้น (ข้อมูลต้นฉบับไม่ถูกแก้) */
  const AIR = [[/ไทยเวียตเจ็ท|thai\s*viet\s*jet/i, "Thai Vietjet"], [/vietjet|เวียตเจ็ท|viet\s*jet/i, "VietJet Air"], [/ไทยแอร์เอเชีย\s*เอ็?กซ์|thai\s*airasia\s*x|air\s*asia\s*x/i, "Thai AirAsia X"],
    [/ไทยแอร์เอเชีย|thai\s*air\s*asia|air\s*asia/i, "AirAsia"], [/การบินไทย|thai\s*airways/i, "Thai Airways"], [/lion/i, "Thai Lion Air"], [/china\s*southern|\bcz\b/i, "China Southern"],
    [/shenzhen/i, "Shenzhen Airlines"], [/sichuan/i, "Sichuan Airlines"], [/emirates/i, "Emirates"], [/vietnam\s*airlines/i, "Vietnam Airlines"], [/west\s*air/i, "West Air"], [/air\s*changan|แอร์ฉางอัน/i, "Air Changan"],
    [/scoot/i, "Scoot"], [/peach|พีช/i, "Peach"], [/jeju/i, "Jeju Air"], [/t.?way/i, "T'way Air"], [/9\s*air/i, "9 Air"], [/turkish/i, "Turkish Airlines"], [/qatar/i, "Qatar Airways"], [/eva/i, "EVA Air"], [/china\s*airlines/i, "China Airlines"]];
  u.airline = a => { if (!a) return ""; for (const [re, n] of AIR) if (re.test(a)) return n; return String(a).trim(); };
})();
