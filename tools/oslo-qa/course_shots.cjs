// 拍幾張 OSLO 課程頁（桌機 1000px＋手機 390px）給人眼檢查排版。輸出 tools/oslo-qa/shots/course-*.png
// 用法：NODE_PATH=E:\NEWTEST\skull-atlas-3d\node_modules node tools/oslo-qa/course_shots.cjs
const { chromium } = require('playwright');
const path = require('path');
const ROOT = path.resolve(__dirname, '..', '..');
const URL = require('url').pathToFileURL(path.join(ROOT, 'index.html')).href;
const OUT = path.join(__dirname, 'shots');
const PICK = [
  ['oslo-u2-surface', 'l2', 3, 'u2-step3-card'],
  ['oslo-u2-surface', 'l2', 11, 'u2-surface-interactive'],
  ['oslo-u4-opt', 'l2', 2, 'u4-radius-curvature'],
  ['oslo-u4-opt', 'l3', 5, 'u4-optimize-interactive'],
  ['oslo-u5-report', 'l2', 4, 'u5-spot-card'],
  ['oslo-u5-report', 'l2', 10, 'u5-report-interactive'],
];
(async () => {
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true });
  const errs = [];
  for (const mode of ['desktop', 'mobile']) {
    const ctx = await b.newContext({ viewport: mode === 'desktop' ? { width: 1000, height: 900 } : { width: 390, height: 844 } });
    const page = await ctx.newPage();
    page.on('pageerror', e => errs.push(`${mode} ${e}`));
    await page.goto(URL);
    await page.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel'));
    const key = await page.evaluate(() => SKEY('learn'));
    for (const [id, lid, si, name] of PICK) {
      await page.evaluate(({ k, id, lid, si }) => { const D = { les: {}, rev: {}, cfg: { battle: false, open: {} }, last: null, stat: {} }; D.les[id + '/' + lid] = { i: si, done: 0, best: 0, run: { ok: 0, n: 0, sub: 0, pk: {}, t0: Date.now() } }; localStorage.setItem(k, JSON.stringify(D)); }, { k: key, id, lid, si });
      await page.reload();
      await page.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel'));
      await page.evaluate(id => { try { VOL.set('muted', true); } catch (e) {} App.go('learn', { pack: id }); }, id);
      const li = await page.evaluate(({ id, lid }) => LEARN_UI.packs.find(x => x.id === id).lessons.findIndex(l => l.id === lid), { id, lid });
      await page.click(`[data-play="${li}"]`);
      await page.waitForTimeout(1200);
      const el = await page.$('#lpBody');
      await el.screenshot({ path: path.join(OUT, `course-${mode}-${name}.png`) });
    }
    await ctx.close();
  }
  console.log(errs.length ? errs.join('\n') : 'ok');
  await b.close();
})();
