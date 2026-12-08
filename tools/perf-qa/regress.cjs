// v234 效能修正的回歸檢查（Edge＋iPad UA／觸控，真實 Web Audio；file://；一次性 context，備份還原 localStorage）
// 用法：node tools/perf-qa/regress.cjs [輸出標籤=regress]   （ROOT=另一份網站根目錄 可拿舊版對照）
const pw = require('playwright'), fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
const repo = path.resolve(__dirname, '../..'), root = process.env.ROOT || repo, tag = process.argv[2] || 'regress';
const results = [], errors = [];
const check = (name, pass, detail) => { results.push({ name, pass: !!pass, detail }); console.log(`${pass ? 'PASS' : 'FAIL'} ${name} ${JSON.stringify(detail)}`); };
(async () => {
  const b = await pw.chromium.launch({ channel: 'msedge', headless: true });
  for (const kind of ['ipad', 'desktop']) {
    const dev = kind === 'ipad' ? { ...pw.devices['iPad (gen 7)'] } : { viewport: { width: 1100, height: 900 } }; delete dev.defaultBrowserType;
    const ctx = await b.newContext(dev);
    await ctx.addInitScript(() => {
      const kd = new Set(), dest = new Set(); window.__t = { kd, dest };
      const E = EventTarget.prototype, oa = E.addEventListener, or = E.removeEventListener;
      E.addEventListener = function (t, f, o) { if (this === document && t === 'keydown') kd.add(f); return oa.call(this, t, f, o); };
      E.removeEventListener = function (t, f, o) { if (this === document && t === 'keydown') kd.delete(f); return or.call(this, t, f, o); };
      const N = AudioNode.prototype, oc = N.connect, od = N.disconnect;
      N.connect = function (d, ...a) { if (d instanceof AudioDestinationNode) dest.add(this); return oc.call(this, d, ...a); };
      N.disconnect = function (...a) { if (!a.length || a[0] instanceof AudioDestinationNode) dest.delete(this); return od.apply(this, a); };
    });
    const page = await ctx.newPage(); page.on('pageerror', e => errors.push(kind + ': ' + e));
    await page.goto(pathToFileURL(path.join(root, 'index.html')).href);
    await page.waitForFunction(() => typeof RunUI !== 'undefined' && typeof Store !== 'undefined'); await page.waitForTimeout(1200);
    const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
    const tap = l => kind === 'ipad' ? l.tap() : l.click();
    try {
      const startRun = async () => { await page.evaluate(() => { U.clearModals(); const r = Run.create({ mode: 'abyss', types: ['single'], pref: 'rand', diff: 0 }); r.spawn(); r.p.hp = r.p.maxHp = 1e7; r.s.mon.hp = r.s.mon.maxHp = 1e7; App.go('run', r); }); await page.waitForTimeout(800); };
      await startRun();
      const kd = () => page.evaluate(() => window.__t.kd.size);
      const answer = async () => { for (let t = 0; t < 3; t++) { try { await page.locator('#qpanel .opt:not([disabled])').first().waitFor({ timeout: 5000 }); break; } catch { await startRun(); } } await tap(page.locator('#qpanel .opt').first()); const cb = page.locator('#qpanel .confirm'); if (await cb.count()) await tap(cb.first()); await page.locator('.next-btn').first().waitFor(); };
      // 1. 答完馬上（<250ms）按繼續，連續 6 題：document 上的 keydown 數不增加
      await answer(); await page.waitForTimeout(600); await tap(page.locator('.next-btn').first()); await page.waitForTimeout(900);
      const k0 = await kd();
      for (let i = 0; i < 6; i++) { await answer(); await tap(page.locator('.next-btn').first()); await page.waitForTimeout(900); }
      const k1 = await kd();
      check(`${kind} 快速按繼續不累積 keydown`, k1 <= k0, { before: k0, after6: k1 });
      // 2. Enter 鍵仍可前往下一題
      await answer(); await page.waitForTimeout(450);
      const qid0 = await page.evaluate(() => CUR.s.curQ);
      await page.keyboard.press('Enter'); await page.waitForTimeout(1200);
      const st = await page.evaluate(() => ({ q: CUR.s.curQ, opts: document.querySelectorAll('#qpanel .opt:not([disabled])').length, next: document.querySelectorAll('.next-btn').length }));
      check(`${kind} 答題後 Enter 仍可繼續`, st.opts > 0 && st.next === 0, { qid0, ...st });
      // 3. 音效播完後節點從輸出拔掉（ipad＝iOS 路徑）
      const a0 = await page.evaluate(() => window.__t.dest.size);
      const ok = await page.evaluate(() => { const c = AUDIO_ENGINE.ac(); if (!c) return 'no ctx'; for (let i = 0; i < 20; i++) ['hit', 'crit', 'correct', 'wrong', 'boom', 'kill'].forEach(n => SFX.play(n)); SFX.combo(5); SFX.chime('birds', .3); SFX.chime('bell', .3); return c.state; });
      const a1 = await page.evaluate(() => window.__t.dest.size);
      await page.waitForTimeout(4500);
      const a2 = await page.evaluate(() => window.__t.dest.size);
      check(`${kind} 音效播完節點會釋放`, a1 > a0 && a2 <= a0 + 0, { ctx: ok, before: a0, playing: a1, after4_5s: a2 });
    } finally {
      await page.evaluate(bk => { localStorage.clear(); Object.entries(bk).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup);
      check(`${kind} 還原 localStorage`, await page.evaluate(bk => localStorage.length === Object.keys(bk).length && Object.entries(bk).every(([k, v]) => localStorage.getItem(k) === v), backup));
      await ctx.close();
    }
  }
  check('無頁面錯誤', errors.length === 0, errors);
  await b.close();
  const pass = results.filter(r => r.pass).length;
  fs.writeFileSync(path.join(repo, '.workers/evidence/physopt-perf', tag + '.json'), JSON.stringify({ at: new Date().toISOString(), root, pass, total: results.length, results }, null, 1));
  console.log(`${pass}/${results.length}`); if (pass !== results.length) process.exitCode = 1;
})().catch(e => { console.error(e); process.exitCode = 1; });
