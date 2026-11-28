// ทดสอบโหมด supabase (Cloudflare Pages) + ปุ่ม Update ด้วยเบราว์เซอร์จริง; Supabase/Function/Realtime จำลองด้วย route + ไลบรารีจำลอง
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const R = []; const ok = (n, c, x = '') => { R.push(c); console.log((c ? 'PASS ' : 'FAIL ') + n + (x ? '  — ' + x : '')); };
const PUB = path.join(__dirname, '../cloudflare/public'), v7 = fs.readFileSync('/tmp/sb_v7.json', 'utf8'), v8 = fs.readFileSync('/tmp/sb_v8.json', 'utf8');
const srv = http.createServer((q, r) => { const f = path.join(PUB, q.url.split('?')[0] === '/' ? 'index.html' : q.url.split('?')[0]); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': f.endsWith('.js') ? 'text/javascript' : 'text/html; charset=utf-8' }); r.end(fs.readFileSync(f)); }).listen(8124);
const STUB = `window.supabase={createClient:()=>({channel:()=>{const ch={on:(a,b,cb)=>{window.__cb=cb;return ch},subscribe:cb=>{window.__status=cb;setTimeout(()=>cb('SUBSCRIBED'),50);return ch}};return ch}})};`;
(async () => {
  const b = await chromium.launch();
  async function mk(cfg, { realtime = 'stub', state = { ver: 7 }, refreshStatus = 202 } = {}) {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } }), p = await ctx.newPage(); p.errs = []; p.posts = []; p.state = state;
    p.on('pageerror', e => p.errs.push(e.message)); p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) p.errs.push(m.text()); });
    await p.route('**/config.js', r => r.fulfill({ contentType: 'text/javascript', body: 'window.TF_CONFIG=' + JSON.stringify(cfg) }));
    await p.route('https://test.supabase.co/rest/v1/tf_live*', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify([{ id: 1, version: p.state.ver, updated: p.state.ver === 7 ? '2026-11-28T10:00:00+00:00' : '2026-11-28T10:20:00+00:00', running: false, next_run: '2026-11-28T10:40:00+00:00' }]) }));
    await p.route('https://test.supabase.co/rest/v1/tf_price_changes*', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify([{ ts: '2026-11-28T10:00:00+00:00', price: 10000, price_old: 15000 }, { ts: '2026-11-28T10:20:00+00:00', price: 9500, price_old: 15000 }]) }));
    await p.route('https://test.supabase.co/rest/v1/tf_snapshots*', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify([{ payload: JSON.parse(p.state.ver === 7 ? v7 : v8) }]) }));
    await p.route('**/api/deals*', r => r.fulfill({ contentType: 'application/json', body: p.state.ver === 7 ? v7 : v8 }));
    await p.route('**/api/refresh', r => { p.posts.push(1); r.fulfill({ status: refreshStatus, contentType: 'application/json', body: JSON.stringify(refreshStatus === 202 ? { status: 'started' } : { status: 'throttled', retry_after: 200 }) }); });
    if (realtime === 'stub') await p.route('https://cdn.jsdelivr.net/**', r => r.fulfill({ contentType: 'text/javascript', body: STUB })); else await p.route('https://cdn.jsdelivr.net/**', r => r.abort());
    await p.goto('http://localhost:8124/'); return p;
  }
  const good = { supabaseUrl: 'https://test.supabase.co', supabaseAnonKey: 'anon', useProxy: true, refresh: false };
  /* 1) ยังไม่ตั้งค่า */
  let p = await mk({ supabaseUrl: 'https://YOUR-PROJECT-REF.supabase.co', supabaseAnonKey: 'YOUR_SUPABASE_ANON_KEY' }); await p.waitForTimeout(1200);
  ok('ยังไม่ตั้งค่า config.js → "ออฟไลน์" พร้อมข้อความบอกวิธีแก้', (await p.textContent('#slab')).includes('ออฟไลน์') && (await p.textContent('#main')).includes('config.js'));
  /* 2) Realtime ใช้ไม่ได้ → ไม่แสดง LIVE */
  p = await mk(good, { realtime: 'blocked' }); await p.waitForSelector('.hero'); await p.waitForTimeout(800);
  let lab = await p.textContent('#slab'); ok('โหลดไลบรารี Realtime ไม่ได้ → ไม่แสดง LIVE (ไม่สด) + บอกว่าตรวจทุก 60 วินาที', !lab.startsWith('LIVE') && lab.includes('ไม่สด'), lab);
  await p.click('#statbtn'); ok('คำอธิบายระบุสาเหตุ', (await p.textContent('#pop')).includes('60 วินาที'));
  /* 3) Realtime ปกติ → LIVE + รับเหตุการณ์ → ข้อมูลอัปเดต + แถบสรุป */
  p = await mk(good); await p.waitForSelector('.hero'); await p.waitForTimeout(600);
  lab = await p.textContent('#slab'); ok('Realtime SUBSCRIBED → แสดง LIVE', lab.startsWith('LIVE'), lab);
  ok('ส่วน "เปลี่ยนไปล่าสุด" แสดงเวลาตรวจและเวลาเปลี่ยนแปลง', (await p.textContent('#main')).includes('ตรวจข้อมูลล่าสุด') && (await p.textContent('#main')).includes('เปลี่ยนแปลงล่าสุด'));
  ok('ชุดข้อมูลแรกระบุว่า "ชุดข้อมูลแรก" ไม่แต่งตัวเลขเปลี่ยนแปลง', (await p.textContent('#main')).includes('ชุดข้อมูลแรก'));
  p.state.ver = 8; await p.evaluate(() => window.__cb({ new: { version: 8, running: false, updated: '2026-11-28T10:20:00+00:00', next_run: '2026-11-28T10:40:00+00:00' } })); await p.waitForTimeout(1200);
  const ban = await p.textContent('#main'); ok('รับ Realtime v8 → แถบสรุปแสดง โปรแกรมใหม่ +3 · ราคาลด 2 · หาย −2', ban.includes('โปรแกรมใหม่ +3') && ban.includes('ราคาลด 2') && ban.includes('โปรแกรมที่หายไป −2'), ban.slice(ban.indexOf('เปลี่ยนไปล่าสุด'), ban.indexOf('เปลี่ยนไปล่าสุด') + 160));
  ok('แจ้งเตือน toast สรุปการอัปเดตอัตโนมัติ', (await p.textContent('#toast')).includes('ข้อมูลอัปเดต'));
  await p.click('#main [data-modal="update"]'); const mb = await p.textContent('#modalbox');
  ok('Modal รายละเอียด: เวลา + ตัวเลขรวมก่อน→หลัง + ตารางตามเว็บ + ตัวอย่างโปรแกรมใหม่/ราคาลด', mb.includes('ตรวจข้อมูลล่าสุด') && mb.includes('รวมตอนนี้') && mb.includes('ทัวร์ใหม่ทดสอบ') && mb.includes('ราคาลดมากสุด') && (await p.locator('#modalbox table').count()) >= 1);
  ok('Modal: ประวัติการเปลี่ยนแปลงมี 2 ครั้ง', mb.includes('ประวัติการเปลี่ยนแปลง (2'));
  await p.click('[data-close]');
  /* ประวัติราคาจาก Supabase (จริงจาก mock 2 จุด) */
  await p.goto('http://localhost:8124/#tours'); await p.waitForSelector('.row'); await p.locator('.row .ti a').first().click(); await p.waitForSelector('[data-hist]'); await p.waitForTimeout(900);
  ok('ประวัติราคา (2 จุดจาก tf_price_changes) วาดกราฟบนหน้ารายละเอียด', (await p.locator('[data-hist] svg').count()) === 1);
  ok('ไม่มี JS error (supabase+realtime)', p.errs.length === 0, p.errs.join('|').slice(0, 200));
  /* 4) ปุ่ม Update โหมด recheck (ไม่มี refresh endpoint) */
  p = await mk(good); await p.waitForSelector('.hero'); await p.waitForTimeout(500);
  ok('ปุ่ม Update เปิดใช้งานในโหมด supabase', !(await p.locator('#updbtn').isDisabled()));
  p.state.ver = 8; await p.click('#updbtn'); await p.waitForTimeout(1500);
  ok('กด Update (recheck) → ได้ v8 และมีสรุป', (await p.textContent('#main')).includes('โปรแกรมใหม่ +3') && p.posts.length === 0, 'POST /api/refresh ต้องไม่ถูกเรียกในโหมด recheck');
  /* 5) ปุ่ม Update โหมด remote (สั่ง workflow) */
  p = await mk({ ...good, refresh: true }); await p.waitForSelector('.hero'); await p.waitForTimeout(500);
  await p.click('#updbtn'); await p.waitForTimeout(400);
  ok('กด Update (remote) → POST /api/refresh + ปุ่ม "กำลังอัปเดต…" และปิดใช้งาน', p.posts.length === 1 && (await p.textContent('#updbtn')).includes('กำลังอัปเดต') && (await p.locator('#updbtn').isDisabled()));
  p.state.ver = 8; await p.evaluate(() => window.__cb({ new: { version: 8, running: false, updated: '2026-11-28T10:20:00+00:00', next_run: '2026-11-28T10:40:00+00:00' } })); await p.waitForTimeout(1500);
  const tt = await p.textContent('#toast'); ok('เสร็จแล้ว: toast "อัปเดตแล้ว" พร้อมตัวเลข + ปุ่มกลับมาใช้ได้', tt.includes('อัปเดตแล้ว') && tt.includes('โปรแกรมใหม่ +3') && !(await p.locator('#updbtn').isDisabled()), tt.slice(0, 140));
  p = await mk({ ...good, refresh: true }, { refreshStatus: 429 }); await p.waitForSelector('.hero'); await p.click('#updbtn'); await p.waitForTimeout(500);
  ok('429 throttled → แจ้งให้รอ ไม่ค้างสถานะกำลังอัปเดต', (await p.textContent('#toast')).includes('200') && !(await p.textContent('#updbtn')).includes('กำลังอัปเดต'));
  /* 6) สแนปช็อต: ปุ่มปิดใช้งานและบอกเหตุผล */
  const sp = await (await b.newContext({ viewport: { width: 1280, height: 900 } })).newPage(); sp.errs = []; sp.on('pageerror', e => sp.errs.push(e.message));
  await sp.goto('file:///home/user/fire-tour/dist/tour-fire.html'); await sp.waitForSelector('.hero');
  ok('Snapshot: ปุ่ม Update ปิดใช้งาน + title อธิบายเหตุผล', (await sp.locator('#updbtn').isDisabled()) && (await sp.locator('#updbtn').getAttribute('title')).includes('สแนปช็อต'));
  ok('Snapshot: ไม่มี JS error', sp.errs.length === 0, sp.errs.join('|'));
  await b.close(); srv.close(); console.log('TOTAL', R.length, 'FAIL', R.filter(x => !x).length); process.exit(R.every(x => x) ? 0 : 1);
})();
