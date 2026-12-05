// 第 6 單元 3D 頁：每一格在 390px／1280px 各截一張（舞台置中），並記錄頁面錯誤、橫向捲動、互動後數字。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/physopt3d-qa/shots-u6.cjs [s6 s7 …]
// 輸出：output/physopt-u6-3d/u6-<寬>-<格>.png、result.json
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), url = require('url');
const ROOT = path.resolve(__dirname, '..', '..'), OUT = path.join(ROOT, 'output', 'physopt-u6-3d');
const only = process.argv.slice(2);
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const result = { date: new Date().toISOString(), views: {} };
  for (const [w, h, touch] of [[390, 844, true], [1280, 900, false]]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, hasTouch: touch, deviceScaleFactor: touch ? 2 : 1 });
    const page = await ctx.newPage(), errs = [];
    page.on('pageerror', e => errs.push('pageerror ' + String(e)));
    page.on('console', m => { if (m.type() === 'error') errs.push('console ' + m.text()); });
    await page.goto(url.pathToFileURL(path.join(ROOT, 'lab/physopt/u6.html')).href);
    await page.waitForFunction(() => window.LAB && LAB.ready);
    const ids = await page.evaluate(() => [...document.querySelectorAll('section.idea[data-scene]')].map(s => s.dataset.scene));
    const secs = {};
    for (const id of ids.filter(i => !only.length || only.includes(i))) {
      await page.evaluate(id => { document.querySelector(`section[data-scene="${id}"] .stage`).scrollIntoView({ block: 'center', behavior: 'instant' }); LAB.goto(id); }, id);
      await page.waitForTimeout(700);
      await page.screenshot({ path: path.join(OUT, `u6-${w}-${id}.png`) });
      // 互動：第一支拉桿拉到另一端，數字要變；再點第一顆「看動畫」回到例題值
      const r = await page.evaluate(id => {
        const sec = document.querySelector(`section[data-scene="${id}"]`), inp = sec.querySelector('input[type=range][data-p]');
        const txt = () => [...sec.querySelectorAll('[data-r]')].map(n => n.textContent).join(' | ');
        const before = txt(), v0 = +inp.value; inp.value = Math.abs(v0 - +inp.max) > Math.abs(v0 - +inp.min) ? inp.max : inp.min; inp.dispatchEvent(new Event('input', { bubbles: true }));
        const moved = txt(); sec.querySelector('[data-set]').click();
        return { before, moved, afterExample: txt(), stageW: sec.querySelector('.stage').clientWidth, secOverflow: sec.scrollWidth - sec.clientWidth };
      }, id);
      await page.waitForTimeout(500);
      await page.screenshot({ path: path.join(OUT, `u6-${w}-${id}-example.png`) });
      secs[id] = r;
    }
    const sw = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    if (!only.length) { await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(300); await page.screenshot({ path: path.join(OUT, `u6-${w}-top.png`) }); await page.screenshot({ path: path.join(OUT, `u6-${w}-full.png`), fullPage: true }); }
    result.views[w] = { sections: ids.length, horizontalOverflow: sw, errors: errs, secs };
    await ctx.close();
  }
  await b.close();
  fs.writeFileSync(path.join(OUT, only.length ? 'result-partial.json' : 'result.json'), JSON.stringify(result, null, 1));
  const bad = Object.values(result.views).some(v => v.errors.length || v.horizontalOverflow > 1);
  console.log(JSON.stringify(Object.fromEntries(Object.entries(result.views).map(([k, v]) => [k, { sections: v.sections, overflow: v.horizontalOverflow, errors: v.errors }])), null, 1));
  process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
