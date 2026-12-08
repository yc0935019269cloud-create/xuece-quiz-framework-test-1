// 長時間遊玩模擬：連續作答 N 題＋反覆進出遠征／首頁／課程，記錄資源增長曲線。
// 用法：node tools/perf-qa/soak.cjs [webkit|chromium] [題數=200] [輸出標籤=run]
// 需 NODE_PATH 指到有 playwright 的 node_modules（例：E:\NEWTEST\skull-atlas-3d\node_modules）
const pw = require('playwright'), fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
const engine = process.argv[2] || 'webkit', N = +(process.argv[3] || 200), tag = process.argv[4] || 'run';
const repo = path.resolve(__dirname, '../..');
// ROOT＝另一份網站根目錄（例：舊版快照），用來做修前／修後對照
const root = process.env.ROOT || repo;
const outDir = path.join(repo, '.workers/evidence/physopt-perf'); fs.mkdirSync(outDir, { recursive: true });

const INIT = () => {
  const P = window.__perf = { adds: 0, removes: 0, live: 0, byType: {}, ivLive: new Set(), toPending: new Set(), raf: 0, ac: 0, audioNew: 0, canvasNew: 0, mo: 0, ro: 0, lsSet: 0, lsSetMs: 0, lsGet: 0, lsGetMs: 0, lsBytes: 0 };
  const reg = new WeakMap(), targets = new Set(); P.targets = targets;
  const ET = EventTarget.prototype, oAdd = ET.addEventListener, oRem = ET.removeEventListener;
  const key = (t, o) => t + '|' + (typeof o === 'boolean' ? o : !!(o && o.capture));
  const glob = t => t === window || t === document || t === document.documentElement || t === document.body;
  ET.addEventListener = function (type, fn, o) {
    if (fn) {
      let m = reg.get(this); if (!m) reg.set(this, m = new Map());
      const k = key(type, o); let s = m.get(k); if (!s) m.set(k, s = new Set());
      if (!s.has(fn)) { s.add(fn); if (typeof WeakRef !== 'undefined' && !m.__r) { m.__r = new WeakRef(this); targets.add(m.__r); } P.live++; P.adds++; if (glob(this)) P.byType[type] = (P.byType[type] || 0) + 1; }
    }
    return oAdd.call(this, type, fn, o);
  };
  ET.removeEventListener = function (type, fn, o) {
    const m = reg.get(this), s = m && m.get(key(type, o));
    if (s && s.delete(fn)) { P.live--; P.removes++; if (glob(this)) P.byType[type]--; }
    return oRem.call(this, type, fn, o);
  };
  P.breakdown = () => { const o = {}; for (const r of targets) { const t = r.deref(); if (!t) { targets.delete(r); continue; } const m = reg.get(t); if (!m) continue;
    const name = t === window ? 'window' : t === document ? 'document' : t.nodeType === 1 ? (t.tagName.toLowerCase() + (t.id ? '#' + t.id : t.className && typeof t.className === 'string' ? '.' + t.className.split(' ')[0] : '') + (t.isConnected ? '' : '(detached)')) : (t.constructor && t.constructor.name) || '?';
    for (const [k, set] of m) if (set.size) { const kk = name + ' ' + k.split('|')[0]; o[kk] = (o[kk] || 0) + set.size; } } return o; };
  const oSI = window.setInterval, oCI = window.clearInterval, oST = window.setTimeout, oCT = window.clearTimeout;
  window.setInterval = function (f, ...a) { const id = oSI.call(this, f, ...a); P.ivLive.add(id); return id; };
  window.clearInterval = function (id) { P.ivLive.delete(id); return oCI.call(this, id); };
  window.setTimeout = function (f, ...a) { let id; const g = typeof f === 'function' ? function () { P.toPending.delete(id); return f.apply(this, arguments); } : f; id = oST.call(this, g, ...a); P.toPending.add(id); return id; };
  window.clearTimeout = function (id) { P.toPending.delete(id); return oCT.call(this, id); };
  const oRAF = window.requestAnimationFrame; window.requestAnimationFrame = function (f) { P.raf++; return oRAF.call(this, f); };
  for (const n of ['AudioContext', 'webkitAudioContext']) { const C = window[n]; if (C && !C.__w) { const W = function (...a) { P.ac++; return new C(...a); }; W.prototype = C.prototype; W.__w = 1; window[n] = W; } }
  P.anodes = 0; for (const n of ['createBufferSource', 'createOscillator', 'createGain', 'createBuffer', 'createMediaElementSource', 'createBiquadFilter']) { const B = (window.BaseAudioContext || window.AudioContext || {}).prototype; if (B && B[n]) { const o = B[n]; B[n] = function (...a) { P.anodes++; return o.apply(this, a); }; } }
  // 接到 destination 而且還沒 disconnect 的節點數（iOS WebKit 不會自動回收這些節點，音訊執行緒每個 render quantum 都要處理）
  P.dest = new Set(); { const N = window.AudioNode && AudioNode.prototype; if (N) { const oc = N.connect, od = N.disconnect;
    N.connect = function (d, ...a) { if (window.AudioDestinationNode && d instanceof AudioDestinationNode) P.dest.add(this); return oc.call(this, d, ...a); };
    N.disconnect = function (...a) { if (!a.length || (window.AudioDestinationNode && a[0] instanceof AudioDestinationNode)) P.dest.delete(this); return od.apply(this, a); }; } }
  P.clickMs = []; addEventListener('click', e => { P._c0 = performance.now(); }, true); addEventListener('click', e => { if (P._c0) P.clickMs.push(performance.now() - P._c0); P._c0 = 0; });
  P.frames = () => new Promise(res => { const ts = []; const f = t => { ts.push(t); if (ts.length < 90) requestAnimationFrame(f); else { const d = ts.slice(1).map((x, i) => x - ts[i]).sort((a, b) => a - b); res({ avg: +(d.reduce((a, b) => a + b, 0) / d.length).toFixed(1), p95: +d[Math.floor(d.length * .95)].toFixed(1) }); } }; requestAnimationFrame(f); });
  if (window.Audio) { const A = window.Audio; window.Audio = function (...a) { P.audioNew++; return new A(...a); }; window.Audio.prototype = A.prototype; }
  const oCE = Document.prototype.createElement; Document.prototype.createElement = function (n, ...a) { const t = String(n).toLowerCase(); if (t === 'canvas') P.canvasNew++; if (t === 'audio') P.audioNew++; return oCE.call(this, n, ...a); };
  for (const [n, f] of [['MutationObserver', 'mo'], ['ResizeObserver', 'ro']]) { const C = window[n]; if (!C) continue; window[n] = class extends C { constructor(...a) { super(...a); P[f]++; } }; }
  const S = Storage.prototype, oSet = S.setItem, oGet = S.getItem;
  S.setItem = function (k, v) { const t = performance.now(); const r = oSet.call(this, k, v); P.lsSetMs += performance.now() - t; P.lsSet++; P.lsBytes += String(v).length; return r; };
  S.getItem = function (k) { const t = performance.now(); const r = oGet.call(this, k); P.lsGetMs += performance.now() - t; P.lsGet++; return r; };
};

(async () => {
  const L = pw[engine === 'webkit' ? 'webkit' : 'chromium'];
  const opts = engine !== 'webkit' ? { channel: 'msedge', headless: true } : { headless: true, executablePath: process.env.WK_EXE || undefined };
  const browser = await L.launch(opts);
  // ios-chromium：Chromium 引擎＋iPad UA／觸控（Windows 版 WebKit 沒有 AudioContext，用它跑 iOS 音訊路徑）
  const dev = engine === 'webkit' ? pw.devices['iPad (gen 7)'] : engine === 'ios-chromium' ? { ...pw.devices['iPad (gen 7)'], defaultBrowserType: undefined } : { viewport: { width: 1100, height: 900 } };
  delete dev.defaultBrowserType;
  const ac0 = process.env.NOAUDIO ? {} : {};
  const ctx = await browser.newContext({ ...dev });
  await ctx.addInitScript(INIT);
  const page = await ctx.newPage();
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  let cdp = null; if (engine !== 'webkit') { cdp = await ctx.newCDPSession(page); await cdp.send('HeapProfiler.enable'); }
  await page.goto(pathToFileURL(path.join(root, 'index.html')).href);
  await page.waitForFunction(() => typeof RunUI !== 'undefined' && typeof Store !== 'undefined' && typeof LEARN_UI !== 'undefined');
  await page.waitForTimeout(1500);
  const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
  if (process.env.SEED) {
    // 模擬重度使用者：所有題目都有作答紀錄、三分之一在錯題本（只在這個一次性 context）
    const seeded = await page.evaluate(() => { const now = Date.now(); QB.questions.forEach((q, i) => { Store.qs[q.id] = { a: 3, c: 2, w: 1, last: i % 2, t: now - i * 1000 }; if (i % 3 === 0) Store.wrong[q.id] = { t: now, n: 2, streak: 0, done: false }; }); Store.record(QB.questions[0].id, true); return { qs: Object.keys(Store.qs).length, bytes: JSON.stringify(localStorage).length }; });
    console.log('seeded', JSON.stringify(seeded));
  }
  const samples = [];
  const sample = async (i, phase, extra = {}) => {
    let heap = null;
    if (cdp) { await cdp.send('HeapProfiler.collectGarbage'); const m = await page.evaluate(() => performance.memory ? performance.memory.usedJSHeapSize : null); heap = m; }
    const s = await page.evaluate(() => { const P = window.__perf; return {
      dom: document.getElementsByTagName('*').length, live: P.live, adds: P.adds, glob: Object.fromEntries(Object.entries(P.byType).filter(([, v]) => v > 0)),
      intervals: P.ivLive.size, timeouts: P.toPending.size, raf: P.raf, ac: P.ac, audioNew: P.audioNew, mediaInDom: document.querySelectorAll('audio,video').length,
      canvasNew: P.canvasNew, canvasInDom: document.querySelectorAll('canvas').length, iframes: document.querySelectorAll('iframe').length,
      mo: P.mo, ro: P.ro, liveBy: P.breakdown(), anims: document.getAnimations ? document.getAnimations().length : -1,
      lsSet: P.lsSet, lsSetMs: +P.lsSetMs.toFixed(1), lsGet: P.lsGet, lsGetMs: +P.lsGetMs.toFixed(1), lsBytes: P.lsBytes, lsTotal: JSON.stringify(localStorage).length, anodes: P.anodes, destLive: P.dest.size, acState: window.AUDIO_ENGINE ? AUDIO_ENGINE.status().state : null, hapSw: document.querySelectorAll('.hap-sw').length, fxEls: document.querySelectorAll('.fx').length, imgs: document.images.length }; });
    s.frames = await page.evaluate(() => window.__perf.frames());
    samples.push({ i, phase, heap, ...s, ...extra });
  };
  const startRun = () => page.evaluate(() => {
    U.clearModals();
    const subj = Object.keys(Store.SUBJ || {}).find(k => k === 'physopt') || null;
    const cfg = { mode: 'abyss', title: 'soak', types: ['single'], pref: 'rand', diff: 0 };
    if (subj) cfg.subjects = [subj];
    const r = Run.create(cfg); r.spawn(); r.p.hp = r.p.maxHp = 1e7; r.s.mon.hp = r.s.mon.maxHp = 1e7;
    App.go('run', r);
  });
  const TRUST = !process.env.SYNTH;
  const tapOrClick = loc => (dev.hasTouch ? loc.tap({ timeout: 4000 }) : loc.click({ timeout: 4000 }));
  const answer = async () => {
    const idx = await page.evaluate(() => {
      const ops = [...document.querySelectorAll('#qpanel .opt')]; const i = ops.findIndex(b => !b.disabled && !b.classList.contains('elim'));
      if (i < 0) return -1;
      if (window.CUR && CUR.p) { CUR.p.hp = Math.max(CUR.p.hp, 1e6); if (CUR.s.mon) CUR.s.mon.hp = Math.max(CUR.s.mon.hp, 1e6); }
      window.__perf.clickMs = []; window.__perf._ls0 = window.__perf.lsSetMs + window.__perf.lsGetMs; return i;
    });
    if (idx < 0) return null;
    if (!TRUST) return page.evaluate(() => { const op = [...document.querySelectorAll('#qpanel .opt')].find(b => !b.disabled); const t = performance.now(); op.click(); const cb = document.querySelector('#qpanel .confirm'); if (cb) cb.click(); return { ms: +(performance.now() - t).toFixed(2), lsMs: 0 }; });
    await tapOrClick(page.locator('#qpanel .opt').nth(idx)).catch(() => {});
    const cb = page.locator('#qpanel .confirm'); if (await cb.count()) await tapOrClick(cb.first()).catch(() => {});
    return page.evaluate(() => ({ ms: +window.__perf.clickMs.reduce((a, b) => a + b, 0).toFixed(2), lsMs: +(window.__perf.lsSetMs + window.__perf.lsGetMs - window.__perf._ls0).toFixed(2) }));
  };
  const lat = [];
  await startRun(); await page.waitForTimeout(800); await sample(0, 'start');
  let done = 0, stuck = 0;
  while (done < N) {
    const r = await answer();
    if (!r) {
      if (++stuck > 20) { await startRun(); stuck = 0; }
      await page.waitForTimeout(150); continue;
    }
    stuck = 0; done++; lat.push({ i: done, ...r });
    try { await page.locator('.next-btn').first().waitFor({ timeout: 6000 }); await tapOrClick(page.locator('.next-btn').first()); } catch { await startRun(); }
    await page.waitForTimeout(250);
    if (done % 25 === 0) {
      // 反覆進出：首頁 → 課程（翻幾頁）→ 新遠征
      await page.evaluate(() => App.go('hub')); await page.waitForTimeout(600);
      await page.evaluate(() => { U.clearModals(); App.go('learn', { pack: 'physopt-u5-matrix' }); }); await page.waitForTimeout(500);
      const pb = page.locator('[data-play]').first(); if (await pb.count()) { await tapOrClick(pb).catch(() => {}); await page.waitForTimeout(600);
        for (let k = 0; k < 6; k++) { const ch = page.locator('.lp .opt:not([disabled])').first(); if (await ch.count()) { await tapOrClick(ch).catch(() => {}); await page.waitForTimeout(300); }
          const nx = page.locator('button:has-text("繼續")').last(); if (await nx.count()) await tapOrClick(nx).catch(() => {}); await page.waitForTimeout(300); } }
      await page.evaluate(() => App.go('hub')); await page.waitForTimeout(400);
      await startRun(); await page.waitForTimeout(800);
      const recent = lat.slice(-25); await sample(done, 'cycle', { ansMsAvg: +(recent.reduce((a, b) => a + b.ms, 0) / recent.length).toFixed(2), lsMsAvg: +(recent.reduce((a, b) => a + b.lsMs, 0) / recent.length).toFixed(2) });
      console.log(JSON.stringify(samples[samples.length - 1]));
    }
  }
  await page.evaluate(() => App.go('hub')); await page.waitForTimeout(3000); await sample(done, 'idle-end');
  await page.screenshot({ path: path.join(outDir, `${tag}-${engine}-end.png`) });
  await page.evaluate(b => { localStorage.clear(); Object.entries(b).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup);
  const out = { at: new Date().toISOString(), engine, device: engine === 'webkit' ? 'WebKit＋iPad (gen 7) 模擬' : engine === 'ios-chromium' ? 'Edge＋iPad UA／觸控' : 'Edge 1100px', answered: done, errors, samples, latency: lat };
  fs.writeFileSync(path.join(outDir, `${tag}-${engine}.json`), JSON.stringify(out, null, 1));
  console.log('DONE', done, 'errors', errors.length);
  await browser.close();
})().catch(e => { console.error(e); process.exitCode = 1; });
