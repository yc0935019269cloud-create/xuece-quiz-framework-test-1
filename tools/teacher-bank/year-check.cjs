// 「老師抓的」題庫的年份篩選：每題帶 year、Store.filter 依題目年份篩、題本挑選器的年份 chip 留下這批題本、
// 自由遠征與題庫頁選年份後真的出現老師抓的題。一次性 Edge headless context、file://，備份還原 localStorage。
// 用法：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/teacher-bank/year-check.cjs
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const { pathToFileURL } = require('url');
const root = path.resolve(__dirname, '../..');
const shotDir = path.join(root, '.workers', 'teacher-year-shots');
fs.mkdirSync(shotDir, { recursive: true });
const out = { checks: [], errors: [] };
const check = (name, pass, actual) => out.checks.push({ name, pass: !!pass, actual });
const TS = 'physopt/老師抓的（國考複習網站）';
const YEAR = 108;

// 網站原始資料的年份分布（正本）
const raw = JSON.parse(fs.readFileSync(path.join(root, 'data/teacher/site-physio-raw.json'), 'utf8'));
const rawYear = {}; raw.questions.forEach(q => { rawYear[q.y] = (rawYear[q.y] || 0) + 1; });
const rawById = Object.fromEntries(raw.questions.map(q => [q.id, q.y]));

async function boot(page) {
  await page.goto(pathToFileURL(path.join(root, 'index.html')).href);
  await page.waitForFunction(() => typeof Screens !== 'undefined' && typeof Store !== 'undefined' && Store.profile);
}

(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  for (const width of [1100, 390]) {
    const ctx = await browser.newContext({ viewport: { width, height: 900 } });
    const page = await ctx.newPage();
    page.on('pageerror', e => out.errors.push(`${width}: ${e}`));
    await boot(page);
    const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
    try {
      const src = fs.readFileSync(path.join(root, 'js/screens.js'), 'utf8');
      const newsIds = [...src.match(/const NEWS = \[([\s\S]*?)\n  \];/)[1].matchAll(/\{\s*id:\s*['"]([^'"]+)['"]/g)].map(m => m[1]);
      await page.evaluate(ids => { Store.profile.starterPicked = true; Store.profile.newsSeen = ids; Store.saveProfile(); Store.clearRun && Store.clearRun(); }, newsIds);
      await boot(page);
      await page.evaluate(() => U.clearModals());

      // ---- 資料層 ----
      const d = await page.evaluate(() => {
        const ex = QB.exams.filter(e => e.id.startsWith('physopt-teachersite-'));
        const ids = ex.map(e => e.id);
        const qs = QB.questions.filter(q => ids.includes(q.exam));
        const byYear = {}; for (let y = 106; y <= 115; y++) byYear[y] = Store.filter({ exams: ids, years: [y] }).length;
        return { units: [...new Set(ex.map(e => e.id.replace(/^physopt-teachersite-(u\d+)-.*$/, '$1')))], years: Object.fromEntries(ex.map(e => [e.id, e.years])),
          qyears: qs.map(q => [q.id.replace(/^physopt-teachersite-u\d+-/, ''), q.year]), byYear, all: Store.filter({ exams: ids, years: [106, 107, 108, 109, 110, 111, 112, 113, 114, 115] }).length };
      });
      check(`${width} 題本涵蓋 u6～u12 七個單元`, d.units.join(',') === 'u6,u7,u8,u9,u10,u11,u12', d.units);
      const bad = d.qyears.filter(([n, y]) => rawById[n] == null || rawById[n] !== y);
      check(`${width} 273 題每題 year 與網站原始資料一致`, d.qyears.length === 273 && bad.length === 0, { n: d.qyears.length, bad: bad.slice(0, 5) });
      check(`${width} 每本題本帶 years 清單`, Object.values(d.years).every(a => Array.isArray(a) && a.length), d.years);
      const yDiff = Object.keys(rawYear).filter(y => d.byYear[y] !== rawYear[y]);
      check(`${width} Store.filter 依年份篩：各年題數＝網站原始分布`, yDiff.length === 0, { got: d.byYear, want: rawYear });
      check(`${width} 106～115 全選＝273 題`, d.all === 273, d.all);

      // 既有題本（path 有年份層、題目無 year）的年份篩選不變
      const reg = await page.evaluate(() => {
        const re = /^\s*(\d{2,3})\s*年(國考)?\s*$/;
        const py = e => { if (e.year != null && e.year !== '') return Number(e.year); for (const x of e.path || []) { const m = re.exec(String(x)); if (m) return Number(m[1]); } return null; };
        const res = {};
        for (const y of [106, 110, 114]) {
          const want = QB.questions.filter(q => q.year == null && !Store.EX[q.exam].optIn && Store.EX[q.exam].subj === 'physopt' && py(Store.EX[q.exam]) === y).length;
          const got = Store.filter({ subjects: ['physopt'], years: [y] }).length;
          res[y] = { want, got };
        }
        return res;
      });
      check(`${width} 既有題本年份篩選結果不變（physopt 106/110/114）`, Object.values(reg).every(r => r.want === r.got && r.got > 0), reg);
      const leak = await page.evaluate(() => Store.filter({ subjects: ['physopt'], exams: [], years: [108] }).filter(q => q.exam.startsWith('physopt-teachersite-')).length);
      check(`${width} 沒勾題本時仍不混入（optIn 不變）`, leak === 0, leak);

      // ---- 自由遠征：點年份 chip → 老師抓的仍在樹裡 → 全選 → 題數＝該年題數 ----
      const expectSets = Object.entries(d.years).filter(([, a]) => a.includes(YEAR)).map(([id]) => id);
      await page.evaluate(() => App.go('free'));
      await page.waitForSelector('#fy');
      await page.locator(`#fy .st-years-top [data-year="${YEAR}"]`).click();
      const phys = page.locator('#fy details[data-key="physopt"]');
      if (await phys.count() && !(await phys.evaluate(e => e.open))) await phys.locator(':scope > summary').first().click();
      const node = page.locator(`#fy details[data-key="${TS}"]`);
      check(`${width} 自由遠征選 ${YEAR} 年後題本樹仍有「老師抓的」`, await node.count() === 1, await node.count());
      if (!(await node.evaluate(e => e.open))) await node.locator(':scope > summary').click();
      const chips = await node.locator(':scope > .st-body .chip[data-v]').evaluateAll(es => es.map(e => e.dataset.v));
      check(`${width} ${YEAR} 年留下含該年題目的單元題本`, chips.length === expectSets.length && chips.every(id => expectSets.includes(id)), { chips, expectSets });
      await node.locator(':scope > summary [data-pick]').click();
      const cnt = await page.locator('#cnt').textContent();
      check(`${width} 全選後符合條件＝${YEAR} 年 ${rawYear[YEAR]} 題`, new RegExp(`符合條件：${rawYear[YEAR]} 題`).test(cnt), cnt);
      await node.scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(shotDir, `free-year${YEAR}-${width}.png`) });

      // ---- 題庫頁：選生理光學＋年份＋老師抓的 → 卡片都是該年老師抓的題 ----
      await page.evaluate(() => App.go('bank'));
      await page.waitForSelector('#fy');
      await page.locator('#fsj .chip[data-v="physopt"]').click();
      await page.locator(`#fy .st-years-top [data-year="${YEAR}"]`).click();
      const bnode = page.locator(`#fy details[data-key="${TS}"]`);
      if (!(await bnode.evaluate(e => e.open))) await bnode.locator(':scope > summary').click();
      await bnode.locator(':scope > summary [data-pick]').click();
      await page.waitForTimeout(400);
      const bcnt = await page.locator('#cnt').textContent();
      check(`${width} 題庫頁共 ${rawYear[YEAR]} 題`, bcnt.includes(`共 ${rawYear[YEAR]} 題`), bcnt);
      const cards = await page.locator('#ql .bank-card').evaluateAll(es => es.map(e => e.textContent.match(/【老師抓的｜(\d+)年/)?.[1] || ''));
      check(`${width} 題庫卡片全是老師抓的 ${YEAR} 年題`, cards.length > 0 && cards.every(y => y === String(YEAR)), cards.slice(0, 10));
      await page.locator('#ql .bank-card').first().scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(shotDir, `bank-year${YEAR}-${width}.png`) });
    } catch (e) {
      out.errors.push(`${width}: ${e.stack || e}`);
      check(`${width} 測試順利執行`, false, String(e));
      await page.screenshot({ path: path.join(shotDir, `error-${width}.png`) }).catch(() => {});
    } finally {
      await page.evaluate(b => { localStorage.clear(); Object.entries(b).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup);
      check(`${width} 還原 localStorage`, await page.evaluate(b => localStorage.length === Object.keys(b).length, backup));
      await ctx.close();
    }
  }
  await browser.close();
  check('沒有頁面錯誤', out.errors.length === 0, out.errors);
  out.passed = out.checks.filter(c => c.pass).length; out.total = out.checks.length;
  fs.writeFileSync(path.join(root, '.workers', 'teacher-year-qa.json'), JSON.stringify(out, null, 2) + '\n');
  console.log(`${out.passed}/${out.total}`, JSON.stringify(out.checks.filter(c => !c.pass)).slice(0, 3000));
  if (out.passed !== out.total) process.exitCode = 1;
})().catch(e => { console.error(e); process.exitCode = 1; });
