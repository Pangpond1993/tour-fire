/* TOUR FIRE — 04 rank: Deal Score + ป้าย (badge) — เกณฑ์ตรงกับ pipeline.rank_deals() และเปิดเผยให้ผู้ใช้เห็นทั้งหมด */
(function () {
  const u = TF.u;
  TF.rank = {
    PARTS: [["discount", "ส่วนลด", 40, "ส่วนลดจริงจากราคาเดิมที่เว็บต้นทางแสดง (เต็มที่ 50% = 40 คะแนน)"], ["price", "ราคาเทียบกลุ่ม", 25, "ตำแหน่งราคาเทียบรอบอื่นในประเทศและช่วงจำนวนวันเดียวกัน (ถูกสุด = 25) ถ้ากลุ่มมีน้อยกว่า 8 รอบ ให้คะแนนกลาง"],
      ["urgency", "ใกล้วันเดินทาง", 15, "≤7 วัน = 15 · ≤14 = 11 · ≤30 = 7 · ≤60 = 3"], ["scarcity", "ที่นั่งใกล้เต็ม", 10, "ใช้จำนวนที่นั่งจริงถ้าเว็บแจ้ง (≤3 = 10) ไม่งั้นใช้สถานะ (ใกล้เต็ม = 8, เหลือน้อย = 5)"],
      ["completeness", "ความครบของข้อมูล", 10, "ข้อมูลที่รู้จริง: ราคาเดิม, จำนวนที่นั่ง, สายการบิน, จำนวนวัน, ไฮไลท์ (ข้อละ 2)"]],
    BADGES: {
      recommended: { label: "แนะนำ", tone: "ok", tip: "Deal Score ≥ 70, ข้อมูลครบ ≥ 6/10 และไม่มีธงข้อมูลผิดปกติ" },
      cheapest: { label: "ถูกที่สุดในกลุ่ม", tone: "ok", tip: "ราคาต่ำสุดในประเทศ+ช่วงจำนวนวันเดียวกัน (กลุ่มต้องมี ≥ 8 รอบ)" },
      biggest_discount: { label: "ลดมาก", tone: "fire", tip: "ส่วนลดจากราคาเดิมที่เว็บแสดง ≥ 35%" },
      last_minute: { label: "ใกล้วันเดินทาง", tone: "warn", tip: "ออกเดินทางภายใน 14 วัน" },
      almost_full: { label: "ที่นั่งใกล้เต็ม", tone: "warn", tip: "เหลือ ≤ 5 ที่ (ถ้าเว็บบอกจำนวน) หรือสถานะ 'ใกล้เต็ม'" },
      best_value: { label: "คุ้มค่า", tone: "info", tip: "ราคาอยู่ในส่วนล่าง 25% ของกลุ่ม และลด ≥ 15%" },
      price_check: { label: "ตรวจราคา", tone: "bad", tip: "ราคาต่ำกว่ากึ่งกลางของกลุ่มเกินครึ่ง ไม่ได้แปลว่าผิด แต่ควรตรวจกับผู้จัดก่อนจอง" }
    },
    /* ลำดับที่ใช้เป็นแท็บเลือกดู */
    TABS: [["", "ทั้งหมด"], ["recommended", "แนะนำ"], ["cheapest", "ถูกที่สุด"], ["biggest_discount", "ลดมาก"], ["last_minute", "ใกล้วันเดินทาง"], ["almost_full", "ใกล้เต็ม"], ["best_value", "คุ้มค่า"]],
    badge(code) { const b = this.BADGES[code]; return b ? `<span class="b ${b.tone}" title="${u.esc(b.tip)}">${u.esc(b.label)}</span>` : ""; },
    explain(d) {
      if (!d || !d.sp) return "";
      return this.PARTS.map(([k, l, max], i) => `${l} ${d.sp[i]}/${max}`).join(" · ");
    },
    howHTML() {
      return `<p style="font-size:14.5px;margin-bottom:var(--s4)">Deal Score (0–100) คำนวณจาก<b>ข้อมูลจริงของแต่ละรอบเดินทาง</b> ไม่มีการปรับแต่งด้วยมือ</p><div class="tw"><table><tr><th>องค์ประกอบ</th><th class="r">เต็ม</th><th>วิธีคิด</th></tr>${this.PARTS.map(p => `<tr><td>${p[1]}</td><td class="r mono">${p[2]}</td><td style="white-space:normal">${u.esc(p[3])}</td></tr>`).join("")}</table></div>
      <p style="font-size:14.5px;margin:var(--s5) 0 var(--s2)"><b>ป้าย</b> แต่ละป้ายมีเงื่อนไขตายตัว</p>${Object.entries(this.BADGES).map(([k, b]) => `<div class="kv" style="font-size:14px;padding:9px 0"><span class="mk ${b.tone}" style="min-width:140px">${u.esc(b.label)}</span><span style="text-align:right;white-space:normal">${u.esc(b.tip)}</span></div>`).join("")}
      <p class="mute" style="font-size:13px;margin-top:var(--s4)">ข้อจำกัด: ราคาเดิมและส่วนลดเป็นตัวเลขที่เว็บต้นทางแจ้ง ระบบไม่ตรวจว่าราคาเดิมเคยถูกขายจริงหรือไม่</p>`;
    }
  };
})();
