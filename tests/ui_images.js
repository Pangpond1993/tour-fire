// ทดสอบการแสดงรูปโปรแกรม (โหมด supabase, ข้อมูลจำลองที่ใส่ image/thumb ให้บางโปรแกรม; รูปจริงจำลองด้วย route)
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const R = []; const ok = (n, c, x = '') => { R.push(c); console.log((c ? 'PASS ' : 'FAIL ') + n + (x ? '  — ' + x : '')); };
const PUB = path.join(__dirname, '../cloudflare/public'), data = fs.readFileSync('/tmp/sb_img.json', 'utf8');
const srv = http.createServer((q, r) => { const f = path.join(PUB, q.url.split('?')[0] === '/' ? 'index.html' : q.url.split('?')[0]); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': f.endsWith('.js') ? 'text/javascript' : 'text/html; charset=utf-8' }); r.end(fs.readFileSync(f)); }).listen(8126);
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64');
(async () => {
  const b = await chromium.launch(), p = await (await b.newContext({ viewport: { width: 1280, height: 900 } })).newPage(), errs = []; p.on('pageerror', e => errs.push(e.message));
  let imgReq = 0, refs = [];
  await p.route('**/config.js', r => r.fulfill({ contentType: 'text/javascript', body: 'window.TF_CONFIG={supabaseUrl:"https://test.supabase.co",supabaseAnonKey:"anon",useProxy:false}' }));
  await p.route('https://test.supabase.co/rest/v1/tf_live*', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify([{ id: 1, version: 7, updated: '2026-11-28T10:00:00+00:00', running: false }]) }));
  await p.route('https://test.supabase.co/rest/v1/tf_snapshots*', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify([{ payload: JSON.parse(data) }]) }));
  await p.route('https://cdn.jsdelivr.net/**', r => r.abort());
  await p.route('https://imagedelivery.net/**', r => { imgReq++; refs.push(r.request().headers().referer || ''); r.fulfill({ contentType: 'image/png', body: PNG }); });
  await p.goto('http://localhost:8126/#tours'); await p.waitForSelector('.row'); await p.waitForTimeout(800);
  const withThumb = await p.locator('.row .thm img').count(), rows = await p.locator('.row').count();
  ok('แถวที่มี thumb แสดงรูป (ไม่ใช่ทุกแถว)', withThumb > 0 && withThumb <= rows, withThumb + '/' + rows);
  ok('รูปในรายการใช้ lazy + ไม่ส่ง Referer ไปเว็บต้นทาง', (await p.locator('.row .thm img').first().getAttribute('loading')) === 'lazy' && (await p.locator('.row .thm img').first().getAttribute('referrerpolicy')) === 'no-referrer');
  ok('แถวที่ไม่มีรูปไม่มีกล่องรูปว่าง', (await p.locator('.row').evaluateAll(es => es.every(e => !e.querySelector('.thm') || e.querySelector('.thm img')))));
  await p.locator('.row .thm').first().locator('xpath=ancestor::article').locator('.ti a').click(); await p.waitForSelector('.hero-img'); await p.waitForTimeout(400);
  ok('หน้ารายละเอียดมีรูปใหญ่ + เครดิต "ภาพจาก <เว็บ>" + ลิงก์ต้นทาง', (await p.textContent('.hero-img figcaption')).includes('ภาพจาก') && (await p.locator('.hero-img a[href^=http]').count()) === 1);
  // รูปเสีย → ถูกลบ ไม่ทิ้งกล่องว่าง
  const p2 = await (await b.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
  await p2.route('**/config.js', r => r.fulfill({ contentType: 'text/javascript', body: 'window.TF_CONFIG={supabaseUrl:"https://test.supabase.co",supabaseAnonKey:"anon",useProxy:false}' }));
  await p2.route('https://test.supabase.co/rest/v1/tf_live*', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify([{ id: 1, version: 7, updated: '2026-11-28T10:00:00+00:00', running: false }]) }));
  await p2.route('https://test.supabase.co/rest/v1/tf_snapshots*', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify([{ payload: JSON.parse(data) }]) }));
  await p2.route('https://cdn.jsdelivr.net/**', r => r.abort()); await p2.route('https://imagedelivery.net/**', r => r.fulfill({ status: 404, body: '' }));
  await p2.goto('http://localhost:8126/#tours'); await p2.waitForSelector('.row'); await p2.waitForTimeout(1000); for (let k = 0; k < 12 && (await p2.locator('.row .thm img').count()); k++) { await p2.evaluate(() => { const i = document.querySelector('.row .thm img'); i && i.scrollIntoView(); }); await p2.waitForTimeout(400); }
  ok('รูปโหลดไม่ได้ → กล่องรูปถูกลบ ไม่ทิ้งช่องว่าง', (await p2.locator('.row .thm').count()) === 0);
  await p.setViewportSize({ width: 390, height: 800 }); ok('มือถือไม่มี horizontal scroll', await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  ok('ไม่มี JS error', errs.length === 0, errs.join('|'));
  await b.close(); srv.close(); console.log('TOTAL', R.length, 'FAIL', R.filter(x => !x).length); process.exit(R.every(Boolean) ? 0 : 1);
})();
