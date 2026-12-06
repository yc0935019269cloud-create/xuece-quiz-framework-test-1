// 「老師抓的」題本樹的層級：和國考題一樣「單元 → 年份 → 題本（每次考試一本）」。
// 一次性 Edge headless context、file://，備份還原 localStorage。
// 用法：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/teacher-bank/tier-check.cjs [before|after]
//   before：只截圖（改版前的樣子）；after（預設）：截圖＋檢查。
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const { pathToFileURL } = require('url');
const root = path.resolve(__dirname, '../..');
const mode = process.argv[2] || 'after';
const shotDir = path.join(root, '.workers', 'teacher-tier-shots');
fs.mkdirSync(shotDir, { recursive: true });
const out = { mode, checks: [], errors: [], tree: {} };
const check = (name, pass, actual) => out.checks.push({ name, pass: !!pass, actual });
const TS = 'physopt/老師抓的（國考複習網站）';
const EXAM = 'physopt/國考題（期中考範圍）';
const U9 = '第九單元 調節、老花與景深';
const YEAR = 108;

const raw = JSON.parse(fs.readFileSync(path.join(root, 'data/teacher/site-physio-raw.json'), 'utf8'));
const rawById = Object.fromEntries(raw.questions.map(q => [q.id, q.y]));

async function boot(page) {
  await page.goto(pathToFileURL(path.join(root, 'index.html')).href);
  await page.waitForFunction(() => typeof Screens !== 'undefined' && typeof Store !== 'undefined' && Store.profile);
}
async function openNode(page, key) {
  const n = page.locator(`#fy details[data-key="${key}"]`);
  if (!(await n.count())) return null;
  if (!(await n.evaluate(e => e.open))) await n.locator(':scope > summary').first().click();
  return n;
}
// 某節點下的結構：子節點名稱、直接題本 chip
const shape = (page, key) => page.locator(`#fy details[data-key="${key}"]`).evaluate(e => ({
  sub: [...e.querySelectorAll(':scope > .st-body > details.stree')].map(d => d.querySelector(':scope > summary .st-name').textContent),
  chips: [...e.querySelectorAll(':scope > .st-body > .st-sets > .chip[data-v]')].map(c => c.textContent.trim()),
}));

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

      await page.evaluate(() => App.go('free'));
      await page.waitForSelector('#fy');
      await openNode(page, 'physopt');
      // 參考：既有國考題的層級（第一單元 → 年份）
      const ex = await openNode(page, EXAM);
      const exU = `${EXAM}/第一單元 光學共同語言`;
      await openNode(page, exU);
      await openNode(page, `${exU}/106 年`);
      out.tree[`exam-${width}`] = { top: await shape(page, EXAM), unit: await shape(page, exU), year: await shape(page, `${exU}/106 年`) };
      await page.locator(`#fy details[data-key="${exU}"]`).scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(shotDir, `${mode}-exam-tree-${width}.png`) });
      await ex.locator(':scope > summary').first().click(); // 收起

      // 老師抓的
      await openNode(page, TS);
      const tU = `${TS}/${U9}`;
      const hasU = await openNode(page, tU);
      out.tree[`teacher-${width}`] = { top: await shape(page, TS), unit: hasU ? await shape(page, tU) : null };
      if (hasU) {
        const yk = `${tU}/${YEAR} 年`;
        if (await openNode(page, yk)) out.tree[`teacher-${width}`].year = await shape(page, yk);
      }
      await page.locator(`#fy details[data-key="${TS}"]`).scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(shotDir, `${mode}-teacher-tree-${width}.png`) });
      if (mode === 'before') continue;

      // ---- 資料層 ----
      const d = await page.evaluate(() => {
        const ex = QB.exams.filter(e => e.id.startsWith('physopt-teachersite-'));
        const ids = ex.map(e => e.id);
        const qs = QB.questions.filter(q => ids.includes(q.exam));
        return { sets: ex.map(e => ({ id: e.id, path: e.path, optIn: !!e.optIn, years: e.years, count: e.count })), qs: qs.map(q => ({ id: q.id, n: q.n, exam: q.exam, year: q.year })) };
      });
      check(`${width} 共 273 題、題本皆 optIn`, d.qs.length === 273 && d.sets.every(s => s.optIn), { q: d.qs.length, sets: d.sets.length });
      const badPath = d.sets.filter(s => s.path.length !== 4 || s.path[0] !== '生理光學' || s.path[1] !== '老師抓的（國考複習網站）' || !/^第.+單元 /.test(s.path[2]) || !/^\d{3} 年$/.test(s.path[3]));
      check(`${width} 每本 path＝生理光學／老師抓的／單元／N 年（同國考題）`, badPath.length === 0, badPath.slice(0, 3));
      const badYear = d.sets.filter(s => !(s.years && s.years.length === 1 && s.path[3] === `${s.years[0]} 年`));
      check(`${width} 每本只含一個年份且與年份層一致`, badYear.length === 0, badYear.slice(0, 3));
      // 題目 id 沿用 v218（physopt-teachersite-u<單元>-<網站題號>），作答紀錄不會斷
      const site = d.qs.map(q => q.id.match(/^physopt-teachersite-u(\d+)-(\d{6}-\d+)$/));
      const badId = d.qs.filter((q, i) => !site[i] || rawById[site[i][2]] == null || rawById[site[i][2]] !== q.year);
      check(`${width} 題目 id 維持 physopt-teachersite-u<單元>-<網站題號>、年份與網站一致`, badId.length === 0, badId.slice(0, 3));
      const prev = JSON.parse(fs.readFileSync(path.join(__dirname, 'v218-qids.json'), 'utf8'));
      const now = new Set(d.qs.map(q => q.id));
      check(`${width} 與 v218 的 273 個題目 id 完全相同`, prev.length === 273 && prev.every(id => now.has(id)), prev.filter(id => !now.has(id)).slice(0, 5));

      // ---- 樹 ----
      const T = out.tree[`teacher-${width}`];
      check(`${width} 老師抓的第一層＝7 個單元`, T.top.sub.length === 7 && T.top.chips.length === 0, T.top);
      check(`${width} 第九單元下一層＝年份（106～115 年）`, T.unit && T.unit.sub.length === 10 && T.unit.sub.every(s => /^\d{3} 年$/.test(s)) && T.unit.chips.length === 0, T.unit);
      check(`${width} ${YEAR} 年下是題本（特考／高考各一本）`, T.year && T.year.chips.length === 2 && T.year.sub.length === 0, T.year);
      const E = out.tree[`exam-${width}`];
      check(`${width} 和國考題同結構（單元 → 年份 → 題本）`, E.unit.sub.every(s => /^\d{3} 年$/.test(s)) && E.year.chips.length > 0, E.unit);

      // ---- 年份篩選 ----
      await page.locator(`#fy .st-years-top [data-year="${YEAR}"]`).click();
      await openNode(page, 'physopt');
      const node = await openNode(page, TS);
      check(`${width} 選 ${YEAR} 年後仍有老師抓的`, !!node, !!node);
      const pickIds = (await node.locator(':scope > summary [data-pick]').getAttribute('data-pick')).split(',');
      const want = d.qs.filter(q => q.year === YEAR).length;
      const wantSets = d.sets.filter(s => s.years[0] === YEAR).map(s => s.id).sort();
      check(`${width} ${YEAR} 年只留下該年的題本`, pickIds.slice().sort().join() === wantSets.join(), { pickIds, wantSets });
      await node.locator(':scope > summary [data-pick]').click();
      const cnt = await page.locator('#cnt').textContent();
      check(`${width} 全選後符合條件＝${YEAR} 年 ${want} 題`, new RegExp(`符合條件：${want} 題`).test(cnt), cnt);
      await page.screenshot({ path: path.join(shotDir, `after-year${YEAR}-${width}.png`) });

      // ---- 點進作答：只勾第九單元 108 年高考那本 → 出發 → 出題來自它 ----
      await page.evaluate(() => App.go('free'));
      await page.waitForSelector('#fy');
      await openNode(page, 'physopt'); await openNode(page, TS); await openNode(page, tU);
      const yN = await openNode(page, `${tU}/${YEAR} 年`);
      const chip = yN.locator('.chip[data-v]').first();
      const setId = await chip.getAttribute('data-v');
      await chip.click();
      const cnt2 = await page.locator('#cnt').textContent();
      const setCount = d.sets.find(s => s.id === setId).count;
      check(`${width} 勾一本 → 符合條件＝該本題數`, new RegExp(`符合條件：${setCount} 題`).test(cnt2), { setId, cnt2 });
      await page.locator('#go').click();
      for (let i = 0; i < 12 && !(await page.locator('#qpanel .opt').count()); i++) {
        const nodeBtn = page.locator('.map .node.avail, .mnode.avail, [data-node].avail, .node.next').first();
        if (await nodeBtn.count()) await nodeBtn.click().catch(() => {});
        const btn = page.locator('.modal button.px-btn, #scr button.px-btn.gold').first();
        if (!(await page.locator('#qpanel .opt').count()) && await btn.count()) await btn.click().catch(() => {});
        await page.waitForTimeout(500);
      }
      const q = await page.evaluate(() => { const r = typeof CUR !== 'undefined' && CUR ? CUR : null; const id = r && r.s && r.s.curQ; const qq = id && Store.Q[id]; return qq ? { id, exam: qq.exam, key: qq.key, choices: qq.choices } : null; });
      check(`${width} 出題來自所勾的題本`, q && q.exam === setId, { q, setId });
      if (q) {
        await page.locator('#qpanel .opt').nth(q.key.charCodeAt(0) - 65).click();
        await page.waitForTimeout(600);
        const rec = await page.evaluate(id => (Store.profile.stats && Store.profile.stats.byQ && Store.profile.stats.byQ[id]) || (Store.history && Store.history[id]) || document.querySelector('#qpanel .explain, #qpanel .ex') ? true : false, q.id);
        check(`${width} 作答後顯示結果`, rec, rec);
      }
      await page.screenshot({ path: path.join(shotDir, `after-answer-${width}.png`) });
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
  fs.writeFileSync(path.join(root, '.workers', `teacher-tier-${mode}.json`), JSON.stringify(out, null, 2) + '\n');
  console.log(`${out.passed}/${out.total}`, JSON.stringify(out.tree).slice(0, 1500), JSON.stringify(out.checks.filter(c => !c.pass)).slice(0, 3000));
  if (out.passed !== out.total) process.exitCode = 1;
})().catch(e => { console.error(e); process.exitCode = 1; });
