// E2E ของหน้าเว็บ TOUR FIRE v3 (เซิร์ฟเวอร์จริง localhost:8000 + ไฟล์ HTML เดี่ยว) ด้วย Chromium
const { chromium } = require('playwright'); const R = [];
const ok = (n, c, x = '') => { R.push([c, n]); console.log((c ? 'PASS ' : 'FAIL ') + n + (x ? '  — ' + x : '')); };
const num = async p => parseInt((await p.textContent('#rc')).replace(/,/g, '').match(/\d+/)[0]);
(async () => { try {
  const b = await chromium.launch();
  async function mk(w, h, url, wait = '.hero') { const c = await b.newContext({ viewport: { width: w, height: h } }); const p = await c.newPage(); p.errs = []; p.on('pageerror', e => p.errs.push('PAGEERR ' + e.message)); p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) p.errs.push('CONSOLE ' + m.text()); }); await p.goto(url); await p.waitForSelector(wait, { timeout: 25000 }); await p.waitForTimeout(500); return p; }
  const clr = async p => { for (let i = 0; i < 12; i++) { const x = p.locator('#active [data-rm]').first(); if (!await x.count()) break; await x.click(); await p.waitForTimeout(120); } await p.waitForTimeout(250); };
  /* ===== หน้าแรก ===== */
  let p = await mk(1280, 900, 'http://localhost:8000/');
  ok('หน้าแรก: ป้ายขาออกแสดงข้อมูลจริง 8 แถว', (await p.locator('.board .brow').count()) === 8);
  ok('หน้าแรก: สถานะ LIVE (SSE เชื่อมจริง)', (await p.textContent('#slab')).startsWith('LIVE'), await p.textContent('#slab'));
  ok('หน้าแรก: แถบตัวเลขภาพรวม 6 ค่า + ส่วนเปลี่ยนไปล่าสุด + ดัชนีประเทศ + แหล่งข้อมูล', (await p.locator('.facts > div').count()) === 6 && (await p.textContent('#main')).includes('เปลี่ยนไปล่าสุด') && (await p.locator('.dest a').count()) > 10 && (await p.locator('.sec table tr').count()) >= 7);
  ok('หน้าแรก: ไม่มีอีโมจิ/แคปซูล/กล่องการ์ดมุมมน (ตรวจ CSS จริง)', await p.evaluate(() => { const emo = /\p{Extended_Pictographic}/u; const txt = [...document.querySelectorAll('header,.hero,.facts,.sec-h,.foot,nav')].map(e => e.textContent).join(''); const caps = [...document.querySelectorAll('button,a,span,div')].filter(e => parseFloat(getComputedStyle(e).borderTopLeftRadius) >= 12 && e.getBoundingClientRect().width > 0).length; return !emo.test(txt) && caps === 0; }));
  await p.fill('#hq', 'ญี่ปุ่น'); await p.click('#hsearch button[type=submit]'); await p.waitForSelector('#tsearch'); await p.waitForTimeout(600);
  ok('ค้นหาจากหน้าแรก → ไปหน้าค้นหาพร้อมคำค้น', (await p.inputValue('#q')) === 'ญี่ปุ่น' && (await p.locator('.row').count()) > 0 && p.url().endsWith('#tours'));
  /* ===== ค้นหา/กรอง/เรียง ===== */
  await p.fill('#q', ''); await p.waitForTimeout(400); const total = await num(p);
  await p.fill('#q', 'ไม่ลงร้าน 5 วัน งบ 20000'); await p.waitForTimeout(500);
  ok('Smart query เข้าใจ ไม่ลงร้าน/5 วัน/งบ และผลทุกแถว ≤ ฿20,000', (await p.textContent('#understood')).includes('5 วัน') && (await p.$$eval('.row .pr b', e => e.every(x => +x.textContent.replace(/[^\d]/g, '') <= 20000))));
  await p.fill('#q', ''); await p.waitForTimeout(400);
  await p.click('#facets input[data-c="เวียดนาม"]'); await p.waitForTimeout(300); const nv = await num(p);
  ok('กรองประเทศเวียดนาม ผลทุกแถวเป็นเวียดนาม', nv > 0 && nv < total && (await p.$$eval('.row .kick b', e => e.every(x => x.textContent === 'เวียดนาม'))), String(nv));
  await clr(p); await p.selectOption('#sort', 'price'); await p.waitForTimeout(300);
  let pr = await p.$$eval('.row .pr b', e => e.map(x => +x.textContent.replace(/[^\d]/g, ''))); ok('เรียงราคาน้อย→มาก', pr.length > 5 && pr.every((x, i) => !i || pr[i - 1] <= x), pr.slice(0, 4).join(','));
  await p.selectOption('#sort', 'disc'); await p.waitForTimeout(300); let dc = await p.$$eval('.row .pr .off', e => e.map(x => +x.textContent.replace(/[^\d]/g, ''))); ok('เรียงส่วนลดมาก→น้อย (ตัวเลขบนแถวตรงกับที่เรียง)', dc.length > 5 && dc.every((x, i) => !i || dc[i - 1] >= x), dc.slice(0, 4).join(','));
  await p.selectOption('#sort', 'score');
  await p.fill('#from', '2026-12-10'); await p.fill('#to', '2026-12-20'); await p.dispatchEvent('#to', 'change'); await p.waitForTimeout(500);
  const nd = await num(p); ok('เลือกช่วงวันเดินทาง 10–20 ธ.ค.', nd > 0 && nd < total, String(nd));
  ok('วันเริ่มของแถวอยู่ในช่วง', await p.$$eval('.row .dt', els => els.every(e => /#d\.2026-12-(1\d|20)\./.test(e.getAttribute('href')))));
  await clr(p);
  await p.click('#dealtabs [data-badge="cheapest"]'); await p.waitForTimeout(300); ok('แท็บ Deal "ถูกที่สุด" กรองด้วยป้าย', (await p.locator('.row .mk', { hasText: 'ถูกที่สุดในกลุ่ม' }).count()) > 0); await p.click('#dealtabs [data-badge=""]');
  /* ===== รายละเอียด ===== */
  const href = await p.$eval('.row .ti a', a => a.getAttribute('href')), dh = await p.$eval('.row .dt', a => a.getAttribute('href'));
  await p.click('.row .ti a'); await p.waitForSelector('.dgrid'); await p.waitForTimeout(600);
  ok('หน้ารายละเอียดโปรแกรม: หัวเรื่อง ตารางรอบ คะแนน แหล่งที่มา ปุ่มไปเว็บต้นทาง', (await p.locator('h1').count()) === 1 && (await p.locator('.dtab tr').count()) > 1 && (await p.locator('.scorebar').count()) >= 5 && (await p.textContent('#main')).includes('แหล่งที่มาของข้อมูล') && (await p.locator('.side-p a.btn.pri[href^="http"]').count()) === 1);
  ok('ลิงก์ต้นฉบับตรงกับ URL ของโปรแกรม (ไม่ถูกเปลี่ยน)', await p.evaluate(() => { const k = decodeURIComponent(location.hash.slice(3)); return TF.S.byKey.get(k).url === document.querySelector('.side-p a.btn.pri').getAttribute('href'); }));
  await p.locator('.dtab td.d a').first().click(); await p.waitForSelector('.ticket'); await p.waitForTimeout(500);
  ok('หน้ารายละเอียดรอบเดินทาง: ตั๋ว วันที่ใหญ่ ราคา ส่วนลด ที่นั่ง เหตุผลคะแนน ประวัติราคา', (await p.locator('.ticket .bigd').count()) === 1 && (await p.textContent('.ticket')).includes('ราคา/ท่าน') && (await p.locator('.scorebar').count()) >= 5 && (await p.locator('[data-hist]').count()) === 1);
  ok('ราคาบนหน้ารอบเท่ากับข้อมูลต้นฉบับ', await p.evaluate(() => { const m = location.hash.slice(3), i = m.indexOf('.'), date = m.slice(0, i), k = decodeURIComponent(m.slice(i + 1)); const d = TF.S.byKey.get(k)._deps.filter(x => x.start === date).sort((a, b) => a.price - b.price)[0]; return document.querySelector('.ticket dd').textContent.replace(/[^\d]/g, '') === String(d.price); }));
  await p.goto('http://localhost:8000/#d.2099-01-01.' + encodeURIComponent('X:none')); await p.waitForTimeout(600);
  ok('สถานะ Not found: ไม่พบโปรแกรม/รอบ มีทางกลับ', (await p.textContent('#main')).includes('ไม่พบโปรแกรม') && (await p.locator('#main a.btn').count()) >= 1);
  /* ===== เปรียบเทียบ / โปรด ===== */
  await p.goto('http://localhost:8000/#tours'); await p.waitForSelector('.row'); await p.waitForTimeout(400);
  const cm = p.locator('.row [data-cmp]'); await cm.nth(0).click(); await cm.nth(1).click(); await cm.nth(2).click(); await p.waitForTimeout(200);
  ok('ถาดเปรียบเทียบ + ตัวนับที่เมนู', (await p.locator('#tray.on').count()) === 1 && (await p.textContent('.nav')).includes('เปรียบเทียบ3'));
  await p.locator('.row [data-fav]').first().click(); await p.waitForTimeout(200);
  ok('บันทึกรายการโปรด (ไอคอนเปลี่ยนสถานะ + localStorage มีราคา)', (await p.locator('.row [data-fav].on').count()) === 1 && await p.evaluate(() => Object.values(JSON.parse(localStorage.getItem('tf.fav')))[0].price > 0));
  await p.click('#tray a.btn'); await p.waitForSelector('.cmp'); ok('หน้าเปรียบเทียบ: 3 คอลัมน์ + เน้นแถวที่ต่าง + ลิงก์ต้นฉบับ', (await p.locator('.cmp th').count()) === 4 && (await p.locator('.cmp tr.diff').count()) >= 3 && (await p.locator('.cmp a[href^="http"]').count()) >= 3);
  await p.click('.nav a[href="#favorites"]'); await p.waitForTimeout(500); ok('หน้ารายการโปรด: มีรายการ + ส่วนแจ้งเตือนระบุข้อจำกัด', (await p.locator('.row').count()) >= 1 && (await p.textContent('#main')).includes('เฉพาะตอนเปิดหน้านี้ไว้'));
  /* ===== Deal / ปฏิทิน / แหล่งข้อมูล / Modal ===== */
  await p.click('.nav a[href="#deals"]'); await p.waitForSelector('[data-dealall], .sec-h'); await p.waitForTimeout(500); ok('หน้า Deal: 6 หัวข้อ พร้อมเกณฑ์', (await p.locator('.sec-h').count()) === 6 && (await p.textContent('#main')).includes('Deal Score ≥ 70'));
  await p.click('[data-dealall]'); await p.waitForSelector('#tsearch'); ok('ดูทั้งหมดจากหน้า Deal → หน้าค้นหาถูกกรองตามป้าย', (await p.locator('#dealtabs .on').count()) === 1 && (await p.textContent('#dealtabs .on')).length > 0);
  await clr(p); await p.click('.nav a[href="#calendar"]'); await p.waitForSelector('.cal'); await p.click('[data-cal="1"]'); await p.waitForTimeout(300);
  ok('ปฏิทิน: แท่งรายเดือน + ตารางวัน + ราคาต่ำสุดรายวัน', (await p.locator('.mbars button').count()) === 6 && (await p.locator('.day.has').count()) > 10 && /\d/.test(await p.textContent('.day.has .p')));
  await p.locator('.day.has').nth(3).click(); await p.waitForTimeout(300); ok('ปฏิทิน: คลิกวันแล้วแสดงรอบเรียงตามราคา + ช่องไฮไลต์อ่านออก', (await p.locator('.dtab tr').count()) > 1 && await p.evaluate(() => { const e = document.querySelector('.day.in'); return e && getComputedStyle(e).backgroundColor !== getComputedStyle(e).color; }));
  await p.click('.nav a[href="#sources"]'); await p.waitForSelector('.srcblock'); ok('หน้าแหล่งข้อมูล: 6 เว็บ + ความครบข้อมูล + เว็บที่ยังไม่มี + คุณภาพ', (await p.locator('.srcblock').count()) === 6 && (await p.locator('.excl').count()) >= 5 && (await p.textContent('#main')).includes('คุณภาพข้อมูล'));
  await p.click('#main [data-modal="update"]'); ok('Modal การอัปเดต: เวลาตรวจล่าสุด + เปลี่ยนแปลงล่าสุด', (await p.textContent('#modalbox')).includes('ตรวจข้อมูลล่าสุด')); await p.click('[data-close]');
  await p.click('.foot [data-modal="rank"]'); ok('Modal เกณฑ์จัดอันดับ', (await p.textContent('#modalbox')).includes('Deal Score')); await p.keyboard.press('Escape');
  /* ===== ปุ่มอัปเดต (เซิร์ฟเวอร์จริง) ===== */
  await p.goto('http://localhost:8000/'); await p.waitForSelector('.hero'); const stj = await p.evaluate(() => fetch('/api/status').then(r => r.json())); await p.waitForTimeout(300);
  ok('ปุ่ม Update ในโหมด LIVE: ' + (stj.running ? 'เซิร์ฟเวอร์กำลังดึงข้อมูล → ปุ่มปิดและบอก "กำลังอัปเดต"' : 'ว่าง → ปุ่มเปิดใช้งาน'), stj.running ? ((await p.locator('#updbtn').isDisabled()) && (await p.textContent('#updbtn')).includes('กำลังอัปเดต')) : !(await p.locator('#updbtn').isDisabled()), 'running=' + stj.running);
  const r1 = await p.evaluate(async () => { const r = await fetch('/api/refresh', { method: 'POST' }); return [r.status, await r.json()]; });
  const r2 = await p.evaluate(async () => { const r = await fetch('/api/refresh', { method: 'POST' }); return [r.status, await r.json()]; });
  ok('POST /api/refresh: รอบแรก started/running, รอบสอง throttled/running (ไม่ซ้อน)', [202, 200].includes(r1[0]) && ['started', 'running'].includes(r1[1].status) && ([429, 200].includes(r2[0])), JSON.stringify([r1, r2]));
  ok('ไม่มี JS error (desktop live)', p.errs.length === 0, p.errs.join('|').slice(0, 200));
  /* ===== มือถือ ===== */
  const m = await mk(390, 844, 'http://localhost:8000/', '.brow');
  ok('มือถือ: เมนูเปิด/ปิดได้ และมีลิงก์ครบ', await (async () => { await m.click('#menubtn'); const n = await m.locator('#menusheet a').count(); const vis = await m.locator('#menusheet').isVisible(); await m.click('#menubtn'); return vis && n === 7 && !(await m.locator('#menusheet').isVisible()); })());
  await m.goto('http://localhost:8000/#tours'); await m.waitForSelector('.row'); await m.waitForTimeout(400);
  await m.click('#fab'); await m.waitForTimeout(400); ok('มือถือ: แผงตัวกรองเลื่อนเข้า', (await m.locator('#fcol.on').count()) === 1);
  await m.click('#facets input[data-c="ญี่ปุ่น"]'); await m.click('#sdone'); await m.waitForTimeout(400); ok('มือถือ: กรองแล้วผลเปลี่ยน', await m.$$eval('.row .kick b', e => e.length > 0 && e.every(x => x.textContent === 'ญี่ปุ่น')));
  await m.locator('.row .ti a').first().click(); await m.waitForSelector('.dgrid'); ok('มือถือ: หน้ารายละเอียดมีปุ่มไปเว็บต้นทางติดล่างจอ', await m.locator('.sticky-cta').isVisible());
  for (const h of ['', '#tours', '#deals', '#calendar', '#compare', '#favorites', '#sources']) { await m.goto('http://localhost:8000/' + h); await m.waitForSelector('#main > *'); await m.waitForTimeout(300); ok('มือถือ: ไม่มี horizontal scroll ' + (h || '#home'), !(await m.evaluate(() => document.documentElement.scrollWidth > innerWidth))); }
  ok('ไม่มี JS error (mobile)', m.errs.length === 0, m.errs.join('|').slice(0, 200));
  const t = await mk(820, 1000, 'http://localhost:8000/#tours', '.row'); await t.click('#fab'); await t.waitForTimeout(300);
  ok('แท็บเล็ต 820: ตัวกรองเป็นแผงด้านข้าง ไม่ล้นจอ', (await t.locator('#fcol.on').count()) === 1 && !(await t.evaluate(() => document.documentElement.scrollWidth > innerWidth)));
  /* ===== สถานะ: Loading / Offline / Error ===== */
  const c2 = await b.newContext({ viewport: { width: 1280, height: 800 } }); await c2.route('**/api/deals', r => new Promise(() => {})); const lp = await c2.newPage(); await lp.goto('http://localhost:8000/'); await lp.waitForTimeout(900);
  ok('สถานะ Loading: โครงแถว ไม่ใช่หน้าว่าง', (await lp.locator('.sk').count()) >= 3 && (await lp.textContent('#main')).includes('กำลังรวบรวม'));
  const c3 = await b.newContext({ viewport: { width: 1280, height: 800 } }); await c3.route('**/api/deals', r => r.abort()); await c3.route('**/events', r => r.abort()); const ep = await c3.newPage(); await ep.goto('http://localhost:8000/'); await ep.waitForTimeout(1500);
  ok('สถานะ Error/Offline: บอกสาเหตุ + ปุ่มลองใหม่ + ลิงก์ไปหน้าระบบ', (await ep.locator('#retry').count()) === 1 && (await ep.textContent('#slab')).includes('ออฟไลน์'));
  const c4 = await b.newContext({ viewport: { width: 1280, height: 800 } }); await c4.route('**/events', r => r.abort()); const cp = await c4.newPage(); await cp.goto('http://localhost:8000/'); await cp.waitForSelector('.hero'); await cp.waitForTimeout(2500);
  ok('SSE ใช้ไม่ได้: ไม่แสดง LIVE (แสดง "ไม่สด")', !(await cp.textContent('#slab')).startsWith('LIVE') && (await cp.textContent('#slab')).includes('ไม่สด'), await cp.textContent('#slab'));
  const e2 = await mk(1280, 800, 'http://localhost:8000/#tours', '.row'); await e2.fill('#q', 'zzzxxx-ไม่มีแน่นอน'); await e2.waitForTimeout(500);
  ok('สถานะ Empty: ไม่พบผลลัพธ์ + ปุ่มล้างตัวกรอง', (await e2.textContent('#list')).includes('ไม่พบทัวร์ตามเงื่อนไข') && (await e2.locator('#list [data-rm="*"]').count()) === 1);
  /* ===== Snapshot (file://) ===== */
  const s = await mk(1280, 900, 'file:///home/user/fire-tour/dist/tour-fire.html'); const sl = await s.textContent('#slab');
  ok('Snapshot: แสดง "สแนปช็อต" ไม่แสดง LIVE + ปุ่ม Update ปิดพร้อมเหตุผล', sl.includes('สแนปช็อต') && !sl.includes('LIVE') && (await s.locator('#updbtn').isDisabled()) && (await s.locator('#updbtn').getAttribute('title')).includes('สแนปช็อต'), sl);
  const reqs = []; s.on('request', r => { if (/api\/|events/.test(r.url())) reqs.push(r.url()); }); await s.goto('file:///home/user/fire-tour/dist/tour-fire.html#tours'); await s.waitForSelector('.row'); await s.waitForTimeout(1200);
  ok('Snapshot: ค้นหา/ไปหน้ารายการได้ ไม่เรียก /api หรือ /events', reqs.length === 0 && (await s.locator('.row').count()) > 0);
  ok('ไม่มี JS error (snapshot)', s.errs.length === 0, s.errs.join('|').slice(0, 200));
  await b.close(); const f = R.filter(x => !x[0]).length; console.log('\nTOTAL', R.length, 'FAIL', f); process.exit(f ? 1 : 0);
} catch (e) { console.log('TEST ABORTED:', String(e.message).split('\n')[0]); process.exit(2); } })();
