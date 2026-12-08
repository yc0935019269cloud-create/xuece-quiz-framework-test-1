// 量「沒有 disconnect 的 GainNode 留在 destination 上」對音訊算圖成本的影響（OfflineAudioContext，Chromium/Edge）。
// 用法：node tools/perf-qa/audio-bench.cjs   → 輸出 .workers/evidence/physopt-perf/audio-bench.json
const pw = require('playwright'), fs = require('fs'), path = require('path');
(async () => {
  const engines = [['edge', pw.chromium, { channel: 'msedge', headless: true }]];
  if (process.env.WK_EXE) engines.push(['webkit', pw.webkit, { headless: true, executablePath: process.env.WK_EXE }]);
  const out = {};
  for (const [name, L, o] of engines) {
    const b = await L.launch(o), p = await b.newPage();
    out[name] = await p.evaluate(async () => {
      const OAC = window.OfflineAudioContext || window.webkitOfflineAudioContext; if (!OAC) return 'no OfflineAudioContext';
      const res = {};
      for (const n of [0, 200, 1000, 2000]) {
        const c = new OAC(1, 44100 * 5, 44100);
        // 模擬 SFX.tone：oscillator → gain → destination，播完後不 disconnect
        for (let i = 0; i < n; i++) { const osc = c.createOscillator(), g = c.createGain(); g.gain.value = 0.0001; osc.connect(g); g.connect(c.destination); osc.start(0); osc.stop(0.01); }
        const t = performance.now(); await c.startRendering(); res[n] = +(performance.now() - t).toFixed(1);
      }
      return res;
    });
    await b.close();
  }
  const f = path.resolve(__dirname, '../../.workers/evidence/physopt-perf/audio-bench.json');
  fs.writeFileSync(f, JSON.stringify({ at: new Date().toISOString(), note: '算 5 秒音訊所需毫秒；n＝播完但仍接在 destination 的 oscillator+gain 組數', out }, null, 1));
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exitCode = 1; });
