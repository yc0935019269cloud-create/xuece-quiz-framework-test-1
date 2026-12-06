// 「老師抓的」題庫：從自由遠征入口選題本 → 出發 → 作答一題。一次性 Edge headless context、file://，備份還原 localStorage。
// 用法：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/teacher-bank/check.cjs
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const { pathToFileURL } = require('url');
const root = path.resolve(__dirname, '../..');
const shotDir = path.join(root, '.workers', 'teacher-bank-shots');
fs.mkdirSync(shotDir, { recursive: true });
const out = { checks: [], errors: [] };
const check = (name, pass, actual) => out.checks.push({ name, pass: !!pass, actual });
const TS = 'physopt/老師抓的（國考複習網站）';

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

      const data = await page.evaluate(() => {
        const ex = QB.exams.filter(e => e.id.startsWith('physopt-teachersite-'));
        return { sets: ex.map(e => ({ id: e.id, n: e.count, optIn: !!e.optIn, path: e.path })), total: ex.reduce((a, e) => a + e.count, 0) };
      });
      // v219 起每單元依年份分層、每次考試一本（同國考題），共 84 本
      const units = new Set(data.sets.map(s => s.path[2]));
      check(`${width} 7 個單元、84 本題本、共 273 題`, units.size === 7 && data.sets.length === 84 && data.total === 273, { units: [...units], sets: data.sets.length, total: data.total });
      check(`${width} 題本皆 optIn`, data.sets.every(s => s.optIn), data.sets.map(s => s.optIn));
      const leak = await page.evaluate(() => Store.filter({ subjects: ['physopt'], exams: [], types: ['single'] }).filter(q => q.exam.startsWith('physopt-teachersite-')).length);
      check(`${width} 不選題本時不混入一般出題`, leak === 0, leak);

      // 入口：營地 → 自由遠征
      await page.evaluate(() => App.go('free'));
      await page.waitForSelector('#fy');
      const phys = page.locator(`#fy details[data-key="physopt"]`);
      if (await phys.count()) await phys.locator(':scope > summary').first().click();
      const node = page.locator(`#fy details[data-key="${TS}"]`);
      check(`${width} 題本樹有「老師抓的」`, await node.count() === 1, await node.count());
      await node.locator(':scope > summary').click();
      const names = await node.locator(':scope > .st-body > details.stree > summary .st-name').allTextContents();
      check(`${width} 第一層依單元分 7 個`, names.length === 7, names);
      const parentPick = (await phys.locator(':scope > summary [data-pick]').getAttribute('data-pick') || '').split(',');
      check(`${width} 生理光學上層全選不含老師抓的`, !parentPick.some(id => id.startsWith('physopt-teachersite-')), parentPick.length);
      await node.locator(':scope > summary [data-pick]').click();
      const picked = await page.locator('#fy .chip.on[data-v]').evaluateAll(es => es.map(e => e.dataset.v));
      check(`${width} 全選老師抓的 84 本`, picked.length === 84 && picked.every(id => id.startsWith('physopt-teachersite-')), picked.length);
      const cnt = await page.locator('#cnt').textContent();
      check(`${width} 符合條件 273 題`, /符合條件：273 題/.test(cnt), cnt);
      await page.screenshot({ path: path.join(shotDir, `free-pick-${width}.png`), fullPage: false });

      await page.locator('#go').click();
      // 進入遠征：地圖 → 第一個可走節點，直到出現題目
      for (let i = 0; i < 12 && !(await page.locator('#qpanel .opt').count()); i++) {
        const nodeBtn = page.locator('.map .node.avail, .mnode.avail, [data-node].avail, .node.next').first();
        if (await nodeBtn.count()) await nodeBtn.click().catch(() => {});
        const btn = page.locator('.modal button.px-btn, #scr button.px-btn.gold').first();
        if (!(await page.locator('#qpanel .opt').count()) && await btn.count()) await btn.click().catch(() => {});
        await page.waitForTimeout(500);
      }
      const q = await page.evaluate(() => {
        const r = typeof CUR !== 'undefined' && CUR ? CUR : null;
        const id = r && r.s && r.s.curQ;
        const qq = id && Store.Q[id];
        return qq ? { id, exam: qq.exam, key: qq.key, choices: qq.choices, stem: qq.stem.slice(0, 40) } : null;
      });
      check(`${width} 出題來自老師抓的`, q && q.exam.startsWith('physopt-teachersite-'), q);
      await page.screenshot({ path: path.join(shotDir, `battle-q-${width}.png`) });
      if (q) {
        const right = q.choices[q.key.charCodeAt(0) - 65];
        const opts = page.locator('#qpanel .opt');
        const texts = await opts.allTextContents();
        let idx = texts.findIndex(t => t.includes(right));
        if (idx < 0) idx = 0;
        await opts.nth(idx).click();
        if (await page.locator('#qpanel .confirm').count()) await page.locator('#qpanel .confirm').click();
        await page.waitForTimeout(800);
        const rec = await page.evaluate(id => Store.qs[id] || null, q.id);
        check(`${width} 作答寫入紀錄且判對`, rec && rec.a >= 1 && rec.c >= 1 && rec.w === 0 && rec.last === 1, rec);
        const exText = await page.locator('#qpanel').textContent();
        check(`${width} 揭曉後顯示詳解（網站答案／出處）`, exText.includes('網站答案') && exText.includes('出處'), exText.slice(0, 120));
        await page.screenshot({ path: path.join(shotDir, `answered-${width}.png`) });
      }
      const ovf = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth,
        wide: [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1 && getComputedStyle(e).visibility !== 'hidden').slice(0, 8).map(e => (e.id ? '#' + e.id : '') + '.' + String(e.className).slice(0, 40) + ':' + Math.round(e.getBoundingClientRect().right)),
        qpanelOk: (() => { const p = document.querySelector('#qpanel'); return !p || [...p.querySelectorAll('*')].every(e => e.getBoundingClientRect().right <= innerWidth + 1); })() }));
      check(`${width} 題目面板不超出畫面寬`, ovf.qpanelOk, ovf);
      check(`${width} 整頁橫向不溢出`, ovf.sw <= ovf.iw + 1, ovf);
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
  fs.writeFileSync(path.join(root, '.workers', 'teacher-bank-qa.json'), JSON.stringify(out, null, 2) + '\n');
  console.log(`${out.passed}/${out.total}`, JSON.stringify(out.checks.filter(c => !c.pass)).slice(0, 3000));
  if (out.passed !== out.total) process.exitCode = 1;
})().catch(e => { console.error(e); process.exitCode = 1; });
