// 生理光學「老師課堂題（講義原題）」：題數、題本樹清單、從題庫進入作答（含新補的簡報例題）。
// 一次性 Edge headless context、file://，備份還原 localStorage。
// 用法：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/teacher-lecture/check.cjs
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const { pathToFileURL } = require('url');
const root = path.resolve(__dirname, '../..');
const shotDir = path.join(root, 'output', 'playwright');
fs.mkdirSync(shotDir, { recursive: true });
const out = { checks: [], errors: [] };
const check = (name, pass, actual) => out.checks.push({ name, pass: !!pass, actual });
const NODE = 'physopt/老師課堂題（講義原題）';
// 各題本應有題數（講義實有題數，見 docs/teacher-lecture/比對.md）
const EXPECT = {
  'physopt-teacher-u1': 5, 'physopt-teacher-u2': 6, 'physopt-teacher-u3': 27, 'physopt-s115b-teacher-u3': 16,
  'physopt-teacher-u4': 24, 'physopt-s115b-teacher-u4': 15, 'physopt-teacher-u5': 11, 'physopt-teacher-u6': 4,
  'physopt-s115b-teacher-u6b': 10, 'physopt-s115b-teacher-u7': 6, 'physopt-s115b-teacher-u8': 15,
  'physopt-s115b-teacher-u9': 25, 'physopt-s115b-teacher-u10': 8, 'physopt-s115c-teacher-u10': 3,
  'physopt-s115c-teacher-u11': 12, 'physopt-s115c-teacher-u12': 11,
};
const NEW_TOTAL = 49;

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

      // 1. 資料：16 本、各本題數、新補例題數
      const data = await page.evaluate(ids => {
        const ex = QB.exams.filter(e => ids.includes(e.id));
        const qs = Object.values(Store.Q).filter(q => ids.includes(q.exam));
        return { sets: Object.fromEntries(ex.map(e => [e.id, e.count])), paths: [...new Set(ex.map(e => e.path.join('/')))],
          newCount: qs.filter(q => String(q.stem).includes('簡報例題・')).length, types: [...new Set(qs.map(q => q.type))] };
      }, Object.keys(EXPECT));
      const bad = Object.entries(EXPECT).filter(([id, n]) => data.sets[id] !== n);
      check(`${width} 16 本老師課堂題、各本題數符合講義`, Object.keys(data.sets).length === 16 && bad.length === 0, { bad, sets: data.sets });
      check(`${width} 層級同既有（生理光學／老師課堂題（講義原題））`, data.paths.length === 1 && data.paths[0] === '生理光學/老師課堂題（講義原題）', data.paths);
      check(`${width} 新補簡報例題 ${NEW_TOTAL} 題`, data.newCount === NEW_TOTAL, data.newCount);

      // 2. 清單層級：自由遠征的題本樹
      await page.evaluate(() => App.go('free'));
      await page.waitForSelector('#fy');
      const phys = page.locator('#fy details[data-key="physopt"]');
      if (await phys.count()) await phys.locator(':scope > summary').first().click();
      const node = page.locator(`#fy details[data-key="${NODE}"]`);
      check(`${width} 題本樹有「老師課堂題（講義原題）」`, await node.count() === 1, await node.count());
      await node.locator(':scope > summary').click();
      const chips = await node.locator('[data-v]').evaluateAll(es => es.map(e => e.dataset.v));
      check(`${width} 節點下 16 本題本`, new Set(chips).size === 16 && chips.every(id => id in EXPECT_IDS()), chips.length);
      await node.locator(':scope > summary').scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(shotDir, `teacher-lecture-tree-${width}.png`) });

      // 3. 從題庫清單進入作答：第八單元老師課堂題 → 新補的 K 值例題（填答）
      const qid = await page.evaluate(() => Object.values(Store.Q).find(q => q.exam === 'physopt-s115b-teacher-u8' && /角膜 K 值/.test(q.stem) && q.type === 'fill').id);
      await page.evaluate(() => App.go('bank', { subjects: ['physopt'], exams: ['physopt-s115b-teacher-u8'] }));
      await page.waitForSelector('#cnt');
      const cnt = (await page.locator('#cnt').textContent()) || '';
      check(`${width} 題庫篩選第八單元老師課堂題 15 題`, /15/.test(cnt), cnt);
      await page.screenshot({ path: path.join(shotDir, `teacher-lecture-bank-${width}.png`) });
      let card = page.locator('.bank-card, .bank-q, [data-qid]').filter({ hasText: '角膜 K 值' }).first();
      if (!(await card.count())) card = page.locator('article, .card, li').filter({ hasText: '角膜 K 值' }).first();
      // 卡片可能不在第一頁 → 用 practiceModal 備援（與「練習此題」同一函式）
      if (await card.count() && await card.locator('.bank-practice').count()) {
        await card.locator('.bank-practice').click();
        check(`${width} 從題庫卡片按「練習此題」`, true, 'clicked');
      } else {
        await page.evaluate(id => QV.practiceModal(Store.Q[id]), qid);
        check(`${width} 從題庫卡片按「練習此題」`, false, '找不到卡片，改用 practiceModal');
      }
      await page.waitForSelector('.modal input.fill-in');
      await page.locator('.modal input.fill-in').fill('43.27');
      await page.locator('.modal input.fill-in').press('Enter');
      await page.waitForTimeout(700);
      const rec = await page.evaluate(id => Store.qs[id] || null, qid);
      check(`${width} 填答判對並寫入紀錄`, rec && rec.c >= 1 && rec.w === 0, rec);
      const mt = await page.locator('.modal').last().textContent();
      check(`${width} 揭曉後詳解含答案來源（講義簡報）`, mt.includes('答案來源') && mt.includes('簡報'), mt.slice(0, 160));
      await page.screenshot({ path: path.join(shotDir, `teacher-lecture-answer-${width}.png`) });
      await page.evaluate(() => U.clearModals());

      // 4. 開放題（逐步聚散度以外的 open 型）可開啟並顯示參考答案
      const oid = await page.evaluate(() => Object.values(Store.Q).find(q => q.exam === 'physopt-s115b-teacher-u9' && q.type === 'open' && /超焦距/.test(q.stem)).id);
      await page.evaluate(id => QV.practiceModal(Store.Q[id]), oid);
      await page.waitForSelector('.modal');
      const reveal = page.locator('.modal button').filter({ hasText: /看答案|顯示答案|參考答案|揭曉|看詳解/ }).first();
      if (await reveal.count()) await reveal.click();
      await page.waitForTimeout(400);
      const ot = await page.locator('.modal').last().textContent();
      check(`${width} 開放題可開啟並顯示參考答案`, ot.includes('20 cm') || ot.includes('100 cm'), ot.slice(0, 160));
      await page.screenshot({ path: path.join(shotDir, `teacher-lecture-open-${width}.png`) });
      await page.evaluate(() => U.clearModals());

      const sw = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth }));
      check(`${width} 整頁橫向不溢出`, sw.sw <= sw.iw + 1, sw);
    } catch (e) {
      out.errors.push(`${width}: ${e.stack || e}`);
      check(`${width} 測試順利執行`, false, String(e));
      await page.screenshot({ path: path.join(shotDir, `teacher-lecture-error-${width}.png`) }).catch(() => {});
    } finally {
      await page.evaluate(b => { localStorage.clear(); Object.entries(b).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup);
      check(`${width} 還原 localStorage`, await page.evaluate(b => localStorage.length === Object.keys(b).length, backup));
      await ctx.close();
    }
  }
  await browser.close();
  check('沒有頁面錯誤', out.errors.length === 0, out.errors);
  out.passed = out.checks.filter(c => c.pass).length; out.total = out.checks.length;
  fs.mkdirSync(path.join(root, 'docs', 'teacher-lecture'), { recursive: true });
  fs.writeFileSync(path.join(root, 'docs', 'teacher-lecture', 'qa.json'), JSON.stringify(out, null, 2) + '\n');
  console.log(`${out.passed}/${out.total}`, JSON.stringify(out.checks.filter(c => !c.pass)).slice(0, 3000));
  if (out.passed !== out.total) process.exitCode = 1;
})().catch(e => { console.error(e); process.exitCode = 1; });

function EXPECT_IDS() { return EXPECT; }
