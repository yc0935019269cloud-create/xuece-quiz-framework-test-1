// 雲端同步衝突詢問與備份面板的畫面檢查（headless Edge、一次性 context、HTTP）。
// Supabase 請求全部由記憶體假雲端回應（route 攔截 *.supabase.co），不連真實雲端；localStorage 只在一次性 context 內。
// 用法：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/cloud-sync-qa/ui.cjs
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '../..');
const report = { at: new Date().toISOString(), checks: [], issues: [] };
const ok = (name, cond, extra) => { report.checks.push({ name, pass: !!cond, ...(extra !== undefined ? { extra } : {}) }); if (!cond) report.issues.push(name); console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond || extra === undefined ? '' : ' ' + JSON.stringify(extra))); };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.mp3': 'audio/mpeg' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.statusCode = 404; return res.end(); }
  res.setHeader('Content-Type', MIME[path.extname(p)] || 'application/octet-stream'); fs.createReadStream(p).pipe(res);
});
let row = null;
async function mock(route) {
  const req = route.request(), u = new URL(req.url()), m = req.method();
  const json = (code, body) => route.fulfill({ status: code, contentType: 'application/json', body: JSON.stringify(body) });
  if (!u.pathname.startsWith('/rest/v1/saves') || /peglin/.test(u.search)) return json(200, []);
  if (m === 'GET') return json(200, row ? [row] : []);
  const body = JSON.parse(req.postData() || '{}');
  if (m === 'PATCH') { const want = u.searchParams.get('rev'); if (!row || (want && 'eq.' + row.rev !== want)) return json(200, []); Object.assign(row, body); return json(200, [row]); }
  if (m === 'POST') { if (row) return json(409, {}); row = body; return json(201, [body]); }
  return json(400, {});
}
(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const BASE = `http://127.0.0.1:${server.address().port}`;
  const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true });
  const outDir = path.join(ROOT, 'output/playwright'); fs.mkdirSync(outDir, { recursive: true });
  for (const vp of [{ w: 1100, h: 800, tag: 'desktop' }, { w: 390, h: 844, tag: 'mobile' }]) {
    row = null;
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h } });
    await ctx.route(/supabase\.co\//, mock);
    await ctx.addInitScript(() => { window.CLOUD_CFG = { url: 'https://fake-project.supabase.co', key: 'k'.repeat(40) }; });
    const page = await ctx.newPage(); const errs = []; page.on('pageerror', e => errs.push(String(e)));
    await page.goto(BASE + '/index.html'); await page.waitForFunction(() => typeof CLOUD !== 'undefined' && typeof Store !== 'undefined');
    // 本機：866 題、Lv 18；雲端：1093 題、Lv 22，雲端時間較舊（11/26 情境）
    const big = await page.evaluate(() => {
      const mk = (n, lv) => { const o = JSON.parse(Store.exportAll()); delete o.at; o.qs = {}; for (let i = 0; i < n; i++) o.qs['q' + i] = { a: 2, c: 2, w: 0, last: 1, t: 1 }; o.profile.accLv = lv; o.profile.accXp = 10; o.profile.stats.answered = n * 2; return o; };
      Store.importAll(JSON.stringify(mk(866, 18)));
      localStorage.setItem(SKEY('cloud'), JSON.stringify({ sess: { at: 'tok', rt: 'r', exp: 4e9, uid: 'u1', email: 'qa@example.com' }, rev: 3, hash: 'old', seenHash: 'x', localAt: Date.now() }));
      return mk(1093, 22);
    });
    row = { user_id: 'u1', project: 'x', rev: 5, device: 'Windows-abcd', updated_at: '2026-11-25T02:47:00Z', data: big };
    await page.reload(); await page.waitForFunction(() => typeof CLOUD !== 'undefined');
    const modal = page.locator('.modal, [class*=modal]').filter({ hasText: '用雲端的進度' }).last();
    await modal.waitFor({ timeout: 15000 }).catch(() => {});
    const txt = await modal.innerText().catch(() => '');
    ok(`${vp.tag}：開遊戲時跳出詢問，不默默上傳`, /用雲端的進度/.test(txt) && row.rev === 5 && Object.keys(row.data.qs).length === 1093, { rev: row.rev });
    ok(`${vp.tag}：詢問列出雙方等級、經驗、題數`, /Lv 18/.test(txt) && /Lv 22/.test(txt) && /866/.test(txt) && /1,093/.test(txt) && /經驗/.test(txt));
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
    ok(`${vp.tag}：無橫向捲動`, !overflow);
    await page.waitForTimeout(900); await page.screenshot({ path: path.join(outDir, `cloud-sync-ask-${vp.tag}.png`) });
    // 選「用雲端的進度」→ 套用並重新整理
    await Promise.all([page.waitForEvent('load', { timeout: 15000 }), page.getByRole('button', { name: '用雲端的進度' }).click()]);
    await page.waitForFunction(() => typeof Store !== 'undefined');
    const n = await page.evaluate(() => Object.keys(Store.qs).length);
    ok(`${vp.tag}：選用雲端後本機為 1093 題`, n === 1093, n);
    // 備份面板：顯示進度與 ★
    await page.waitForTimeout(800);
    await page.evaluate(() => { U.clearModals && U.clearModals(); CLOUD.open(); });
    const panel = page.locator('text=衝突備份').first(); await panel.waitFor({ timeout: 5000 }).catch(() => {});
    const ptxt = await page.locator('body').innerText();
    ok(`${vp.tag}：備份面板列出備份的進度（等級／題數）`, /衝突備份/.test(ptxt) && /Lv 18/.test(ptxt) && /題數 866/.test(ptxt));
    await page.waitForTimeout(900); await page.screenshot({ path: path.join(outDir, `cloud-sync-panel-${vp.tag}.png`) });
    ok(`${vp.tag}：無頁面錯誤`, errs.length === 0, errs);
    await ctx.close();
  }
  await browser.close(); server.close();
  report.pass = report.checks.filter(c => c.pass).length; report.total = report.checks.length;
  console.log(`\n${report.pass}/${report.total}`);
  fs.mkdirSync(path.join(ROOT, 'docs/cloud-sync'), { recursive: true });
  fs.writeFileSync(path.join(ROOT, 'docs/cloud-sync/ui-qa.json'), JSON.stringify(report, null, 1));
  process.exit(report.issues.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
