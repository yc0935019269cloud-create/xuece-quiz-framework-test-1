// 3D 動畫頁「小步驟」（一格拆成 2～4 個循序漸進的小動畫）的檢查與截圖。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/physopt3d-qa/steps.cjs [u7 u8 …] [--no-shot]
// 檢查（每頁 × 1280px／390px，file://）：計畫裡每一格都有對應步數（EXPECT＝docs/physopt3d/循序拆解計畫.md 的清單）、
// 一開始在第 1 步、「下一步／上一步」與進度條會換步、每一步：說明文字不同、畫布非空白且和上一步不一樣、
// 至少一個看得到的控制與結果列、看得到的結果沒有空白／NaN、看得到的拉桿會改變看得到的數字、
// LAB.aiCtx() 帶目前第幾步且只列看得到的控制；第一步「上一步」停用、最後一步「下一步」停用；
// 例題「看動畫」直接到最後一步；沒有橫向捲動、沒有 console／頁面錯誤；u6 與沒拆的格子沒有步驟列。
// 結果：docs/physopt3d/steps-qa.json；截圖：output/physopt3d-steps/<頁>-<格>-step<n>-<寬>.png。
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), url = require('url');
const ROOT = path.resolve(__dirname, '..', '..');
const EXPECT = { _template: { s1: 2 }, u6: {}, u7: { s3: 3 }, u8: { s3: 2, s5: 3 }, u9: { s1: 3, s3: 4, s5: 3 }, u10: { s1: 3, s3: 3, s5: 3 }, u11: { s3: 3, s4: 3 }, u12: { s1: 3, s2: 3, s5: 3 },
  // 期末考點總整理（2026-12-06，依各頁 <ol class="steps"> 實際步數）
  'final-a': { s1: 3, s2: 3, s3: 5, s6: 3 }, 'final-b': { s1: 3, s2: 3, s3: 3, s4: 5, s5: 3 }, 'final-c': { s1: 3, s2: 3, s3: 3, s4: 3, s5: 4 }, 'final-d': { s1: 3, s2: 4, s3: 3 } };
const args = process.argv.slice(2), NOSHOT = args.includes('--no-shot');
const sel = args.filter(a => !a.startsWith('--')), PAGES = sel.length ? sel : Object.keys(EXPECT);
const fileURL = rel => url.pathToFileURL(path.join(ROOT, rel)).href;
const OUT = path.join(ROOT, 'output', 'physopt3d-steps');
const checks = []; let pass = 0, fail = 0;
const ok = (name, cond, info) => { checks.push({ name, ok: !!cond, info: cond ? undefined : info }); cond ? pass++ : (fail++, console.log('FAIL', name, info || '')); };

// 畫布內容：顏色數、亮點數，以及 64×36 縮圖（比較兩步畫面是否不同）
const canvasStat = () => {
  const c = document.querySelector('.stage canvas'); if (!c || !c.width) return { w: 0 };
  const k = document.createElement('canvas'); k.width = 64; k.height = 36; const x = k.getContext('2d'); x.drawImage(c, 0, 0, 64, 36);
  const d = x.getImageData(0, 0, 64, 36).data, set = new Set(), px = []; let lit = 0;
  for (let i = 0; i < d.length; i += 4) { set.add((d[i] >> 3) << 10 | (d[i + 1] >> 3) << 5 | (d[i + 2] >> 3)); if (d[i] + d[i + 1] + d[i + 2] > 120) lit++; px.push(d[i] >> 2, d[i + 1] >> 2, d[i + 2] >> 2); }
  return { w: c.width, colors: set.size, lit, parent: c.parentNode.parentNode.dataset.scene, px };
};
const diff = (a, b) => { if (!a || !b || a.length !== b.length) return 9999; let n = 0; for (let i = 0; i < a.length; i += 3) if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 6) n++; return n; };
// 這一格目前的狀態（只看「看得到」的東西）
const state = id => {
  const sec = document.querySelector(`section[data-scene="${id}"]`), vis = n => !n.closest('[hidden]') && n.getClientRects().length > 0;
  const bar = sec.querySelector('.stepbar'), ctx = LAB.aiCtx(true);
  return {
    step: LAB.step(id), n: LAB.steps(id), info: bar ? bar.querySelector('.stepinfo').textContent.trim() : '', say: (sec.querySelector('.stepsay') || {}).textContent || '',
    prevOff: bar ? bar.querySelector('[data-go="prev"]').disabled : null, nextOff: bar ? bar.querySelector('[data-go="next"]').disabled : null,
    pipOn: bar ? [...bar.querySelectorAll('.steppips i')].findIndex(p => p.classList.contains('on')) + 1 : 0, pips: bar ? bar.querySelectorAll('.steppips i').length : 0,
    ctl: [...sec.querySelectorAll('[data-p]')].filter(vis).map(e => e.dataset.p), outs: [...sec.querySelectorAll('.out')].filter(vis).length, formula: [...sec.querySelectorAll('.formula')].filter(vis).length,
    bad: [...sec.querySelectorAll('[data-r]')].filter(vis).filter(n => !n.textContent.trim() || /NaN|undefined/.test(n.textContent)).map(n => n.dataset.r),
    P: LAB.get(id), olHidden: getComputedStyle(sec.querySelector('ol.steps')).display === 'none',
    ai: ctx && { id: ctx.id, step: ctx.step, ctl: ctx.controls.map(c => c.key), results: ctx.results.length, formula: ctx.formula.length },
    barBox: bar ? (r => ({ l: r.left, r: r.right, w: innerWidth }))(bar.getBoundingClientRect()) : null,
  };
};

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const summary = {};
  for (const [mode, vp] of [['1280', { width: 1280, height: 900 }], ['390', { width: 390, height: 844 }]]) {
    const ctx = await b.newContext({ viewport: vp, hasTouch: mode === '390', deviceScaleFactor: mode === '390' ? 2 : 1 });
    for (const pg of PAGES) {
      const tag = `${pg} ${mode}`, errs = [], want = EXPECT[pg] || {};
      const page = await ctx.newPage();
      page.on('pageerror', e => errs.push('pageerror ' + String(e)));
      page.on('console', m => { if (m.type() === 'error') errs.push('console ' + m.text()); });
      await page.goto(fileURL(`lab/physopt/${pg}.html`));
      const ready = await page.waitForFunction(() => window.LAB && LAB.ready, null, { timeout: 15000 }).then(() => true, () => false);
      ok(`${tag} LAB 啟動`, ready); if (!ready) { await page.close(); continue; }
      const have = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll('section.idea[data-scene]')].map(s => [s.dataset.scene, LAB.steps(s.dataset.scene)]).filter(x => x[1] > 0)));
      ok(`${tag} 拆步的格子與步數和計畫一致`, JSON.stringify(have) === JSON.stringify(want), `有 ${JSON.stringify(have)}，計畫 ${JSON.stringify(want)}`);
      const plain = await page.evaluate(() => [...document.querySelectorAll('section.idea[data-scene]')].filter(s => !LAB.steps(s.dataset.scene) && (s.querySelector('.stepbar') || s.querySelector('[data-step]'))).map(s => s.dataset.scene));
      ok(`${tag} 沒拆的格子沒有步驟列`, !plain.length, plain.join());
      await page.evaluate(() => { const pp = document.querySelector('.stage .pp'); if (pp && !LAB.paused) pp.click(); });   // 暫停，兩步之間的畫面差異才是步驟造成的
      let nSteps = 0;
      for (const id of Object.keys(have)) {
        const st = `${tag} ${id}`, N = have[id];
        await page.evaluate(id => { document.querySelector(`section[data-scene="${id}"] .stage`).scrollIntoView({ block: 'start', behavior: 'instant' }); scrollBy(0, -110); LAB.goto(id); }, id);
        await page.waitForTimeout(400);
        let prevPx = null, prevSay = null;
        for (let k = 1; k <= N; k++) {
          if (k > 1) { await page.locator(`section[data-scene="${id}"] .stepbar [data-go="next"]`).click(); await page.waitForTimeout(450); }
          const s = await page.evaluate(state, id), cs = await page.evaluate(canvasStat);
          nSteps++;
          ok(`${st} 第 ${k} 步：步驟列顯示第 ${k} ／ ${N} 步`, s.step === k && s.n === N && new RegExp(`第 ${k} ／ ${N} 步`).test(s.info) && s.pipOn === k && s.pips === N && s.olHidden, JSON.stringify({ step: s.step, info: s.info, pip: s.pipOn }));
          ok(`${st} 第 ${k} 步：上一步／下一步按鈕狀態`, s.prevOff === (k === 1) && s.nextOff === (k === N), JSON.stringify({ p: s.prevOff, n: s.nextOff }));
          ok(`${st} 第 ${k} 步：有說明且和上一步不同`, s.say.trim().length >= 6 && s.say !== prevSay, s.say);
          ok(`${st} 第 ${k} 步：畫布非空白`, cs.w > 0 && cs.parent === id && cs.colors >= 4 && cs.lit >= 12, JSON.stringify({ c: cs.colors, lit: cs.lit, parent: cs.parent }));
          if (prevPx) { const d = diff(prevPx, cs.px); ok(`${st} 第 ${k} 步：畫面和上一步不一樣`, d >= 6, `不同的縮圖像素 ${d}`); }
          ok(`${st} 第 ${k} 步：有看得到的控制、公式與結果列`, s.ctl.length >= 1 && s.outs >= 1 && s.formula >= 1, JSON.stringify({ ctl: s.ctl, outs: s.outs, f: s.formula }));
          ok(`${st} 第 ${k} 步：看得到的結果沒有空白／NaN`, !s.bad.length, s.bad.join());
          ok(`${st} 第 ${k} 步：aiCtx 帶到這一步、只列看得到的控制`, s.ai && s.ai.id === id && s.ai.step && s.ai.step.i === k && s.ai.step.n === N && s.ai.step.say.length >= 6 && JSON.stringify(s.ai.ctl) === JSON.stringify(s.ctl) && s.ai.results >= 1, JSON.stringify(s.ai));
          ok(`${st} 第 ${k} 步：步驟列沒有超出畫面`, s.barBox && s.barBox.l >= -1 && s.barBox.r <= s.barBox.w + 1, JSON.stringify(s.barBox));
          // 看得到的拉桿：換一個值，看得到的數字要變（之後還原）
          const sl = await page.evaluate(id => {
            const sec = document.querySelector(`section[data-scene="${id}"]`), vis = n => !n.closest('[hidden]') && n.getClientRects().length > 0, out = [];
            const txt = () => [...sec.querySelectorAll('[data-r]')].filter(vis).map(n => n.textContent).join('|');
            [...sec.querySelectorAll('input[type=range][data-p]')].filter(vis).forEach(inp => {
              const before = txt(), v0 = +inp.value, mn = +inp.min, mx = +inp.max, target = Math.abs(v0 - mx) > Math.abs(v0 - mn) ? mx : mn;
              inp.value = target; inp.dispatchEvent(new Event('input', { bubbles: true }));
              const after = txt(), badNow = [...sec.querySelectorAll('[data-r]')].filter(vis).filter(n => !n.textContent.trim() || /NaN|undefined/.test(n.textContent)).length;
              inp.value = v0; inp.dispatchEvent(new Event('input', { bubbles: true }));
              out.push({ p: inp.dataset.p, changed: before !== after, bad: badNow });
            });
            return out;
          }, id);
          ok(`${st} 第 ${k} 步：看得到的拉桿都會改變看得到的結果`, sl.every(x => x.changed && !x.bad), JSON.stringify(sl));
          await page.waitForTimeout(120);
          if (!NOSHOT) await page.screenshot({ path: path.join(OUT, `${pg}-${id}-step${k}-${mode}.png`) });
          prevPx = cs.px; prevSay = s.say;
        }
        // 上一步：回到 N−1；點進度條：回第 1 步；LAB.step 換步
        await page.locator(`section[data-scene="${id}"] .stepbar [data-go="prev"]`).click(); await page.waitForTimeout(200);
        const back = await page.evaluate(id => LAB.step(id), id);
        ok(`${st} 「上一步」回到第 ${N - 1} 步`, back === N - 1, back);
        await page.locator(`section[data-scene="${id}"] .steppips i`).first().click(); await page.waitForTimeout(200);
        const s1 = await page.evaluate(state, id);
        ok(`${st} 點進度條第一格回到第 1 步`, s1.step === 1 && s1.prevOff && !s1.bad.length, JSON.stringify({ step: s1.step, bad: s1.bad }));
        // 例題「看動畫」：到最後一步（除非 data-set 指定 step）
        const nSee = await page.locator(`section[data-scene="${id}"] .ex [data-set]`).count();
        for (let i = 0; i < nSee; i++) {
          await page.evaluate(id => LAB.step(id, 1), id);
          const loc = page.locator(`section[data-scene="${id}"] .ex [data-set]`).nth(i);
          await loc.scrollIntoViewIfNeeded(); await loc.click(); await page.waitForTimeout(300);
          const r = await page.evaluate(({ id, i }) => { const sec = document.querySelector(`section[data-scene="${id}"]`), w = JSON.parse(sec.querySelectorAll('.ex [data-set]')[i].dataset.set), P = LAB.get(id), vis = n => !n.closest('[hidden]') && n.getClientRects().length > 0; return { step: LAB.step(id), wantStep: w.step || LAB.steps(id), mis: Object.keys(w).filter(k => k !== 'step' && String(P[k]) !== String(w[k]) && Math.abs(P[k] - w[k]) > 1e-9), bad: [...sec.querySelectorAll('[data-r]')].filter(vis).filter(n => !n.textContent.trim() || /NaN|undefined/.test(n.textContent)).length }; }, { id, i });
          ok(`${st} 看動畫 #${i + 1} → 第 ${r.wantStep} 步、數值為例題值`, r.step === r.wantStep && !r.mis.length && !r.bad, JSON.stringify(r));
        }
        await page.evaluate(id => LAB.step(id, 1), id);
      }
      const sw = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      ok(`${tag} 沒有橫向捲動`, sw <= 1, sw);
      ok(`${tag} 沒有錯誤`, !errs.length, errs.slice(0, 3).join(' ; '));
      summary[tag] = { stepped: Object.keys(have).length, steps: nSteps, errors: errs.length };
      await page.close();
    }
    await ctx.close();
  }
  await b.close();
  const out = { date: new Date().toISOString(), pages: PAGES, pass, fail, summary, failed: checks.filter(c => !c.ok), checks };
  fs.writeFileSync(path.join(ROOT, 'docs', 'physopt3d', sel.length ? `steps-qa-partial-${PAGES.join('-')}.json` : 'steps-qa.json'), JSON.stringify(out, null, 1));
  console.log(JSON.stringify({ pass, fail, summary }, null, 1));
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
