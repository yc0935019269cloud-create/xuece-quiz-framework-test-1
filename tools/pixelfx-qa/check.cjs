const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');
(async () => {
  const browser = await chromium.launch({ executablePath: 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe', headless: true });
  const report = { fixture: true, widths: [], errors: [], limitations: ['Synthetic battle stage; actual game triggers, screenshots and 6x CPU frame timings not verified.'] };
  for (const width of [1100, 390]) {
    const context = await browser.newContext({ viewport: { width, height: 850 } });
    const page = await context.newPage();
    page.on('pageerror', e => report.errors.push(e.message));
    await page.goto(pathToFileURL(path.resolve('index.html')).href);
    const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
    try {
      const result = await page.evaluate(async () => {
        const host = document.createElement('div'); host.id = 'stage'; host.style.cssText = 'position:relative;width:100%;height:220px';
        host.innerHTML = '<div id="eHero" style="position:absolute;left:15%;top:45px;width:90px;height:130px"></div><div id="eMon" style="position:absolute;right:15%;top:45px;width:90px;height:130px"></div>';
        document.body.appendChild(host);
        const ids = Object.keys(PixelFXBundle.effects), checks = [];
        for (const id of ids) {
          const started = PFX.play(id, { at: 'mon', speed: 5 });
          let pixels = false;
          for (let n = 0; n < 8 && !pixels; n++) {
            await new Promise(r => setTimeout(r, 20));
            const c = host.querySelector('canvas');
            if (c) { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; for (let i = 3; i < d.length; i += 4) if (d[i]) { pixels = true; break; } }
          }
          await new Promise(r => setTimeout(r, 1100));
          checks.push({ id, started, pixels, removed: !host.querySelector('canvas') });
        }
        Store.settings.pfx = false; const disabled = !PFX.play('spark'); Store.settings.pfx = true;
        PFX.play('spark'); host.remove(); await new Promise(r => setTimeout(r, 150));
        return { checks, disabled };
      });
      report.widths.push({ width, ...result });
    } finally {
      await page.evaluate(saved => { localStorage.clear(); for (const [k, v] of Object.entries(saved)) localStorage.setItem(k, v); }, backup);
      await context.close();
    }
  }
  await browser.close();
  fs.mkdirSync('docs/pixelfx', { recursive: true });
  fs.writeFileSync('docs/pixelfx/qa.json', JSON.stringify(report, null, 2));
  if (report.errors.length || report.widths.some(w => !w.disabled || w.checks.some(c => !c.started || !c.pixels || !c.removed))) process.exitCode = 1;
})().catch(e => { console.error(e); process.exitCode = 1; });
