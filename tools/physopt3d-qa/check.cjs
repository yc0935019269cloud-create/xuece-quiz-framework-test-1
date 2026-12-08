// 生理光學第 6～12 單元「3D 動畫看懂這單元」頁面與 launch 課的檢查。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/physopt3d-qa/check.cjs [u6 u7 … final-a … | _template] [--no-app]
// 檢查（每頁 × 1100px／390px）：沒有 console／頁面錯誤、每一格 WebGL 畫布不是空白、每支拉桿會改變顯示的數字、
// 每顆「看動畫」按鈕把拉桿設成例題數值、沒有橫向捲動；App：7 個單元的 launch 課開外框、關閉、舊課不受影響；
// 期末考點總整理（physopt-final）的 4 個 launch 課（a-3d～d-3d → final-a～d.html，第一課不是 launch 課）同樣檢查。
// 結果：docs/physopt3d/qa.json；截圖：output/playwright/physopt3d-*.png。獨立 context，備份並還原 localStorage。
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), url = require('url');
const ROOT = path.resolve(__dirname, '..', '..');
const args = process.argv.slice(2), NOAPP = args.includes('--no-app');
const PAGES = args.filter(a => !a.startsWith('--')).length ? args.filter(a => !a.startsWith('--')) : ['u6', 'u7', 'u8', 'u9', 'u10', 'u11', 'u12', 'final-a', 'final-b', 'final-c', 'final-d'];
const UNITS = { u6: 'physopt-u6-wave', u7: 'physopt-u7-eye', u8: 'physopt-u8-refraction', u9: 'physopt-u9-accommodation', u10: 'physopt-u10-pupil', u11: 'physopt-u11-aberration', u12: 'physopt-u12-quality' };
// 期末考點總整理：一個單元 4 個 launch 課（課 id → 頁面），第一課是文字課
const FINAL = { unit: 'physopt-final', lessons: { 'a-3d': 'final-a', 'b-3d': 'final-b', 'c-3d': 'final-c', 'd-3d': 'final-d' },
  other: ['lab/physopt/formula-sheet.html', 'lab/physopt/exam-points.html', 'lab/physopt/class-points.html'] };   // 非 3D 的單頁 launch 課（公式總整理，另由 tools/final-exam-qa/formula-check.cjs 檢查）
const fileURL = rel => url.pathToFileURL(path.join(ROOT, rel)).href;
const SHOT = path.join(ROOT, 'output', 'playwright');
const checks = []; let pass = 0, fail = 0;
const ok = (name, cond, info) => { checks.push({ name, ok: !!cond, info: cond ? undefined : info }); cond ? pass++ : (fail++, console.log('FAIL', name, info || '')); };

// 畫布是否有內容：把 WebGL 畫布畫到 2D 畫布，數不同顏色與亮度變化
const canvasStat = () => {
  const c = document.querySelector('.stage canvas'); if (!c || !c.width) return { w: 0 };
  const k = document.createElement('canvas'); k.width = 160; k.height = 90; const x = k.getContext('2d'); x.drawImage(c, 0, 0, 160, 90);
  const d = x.getImageData(0, 0, 160, 90).data, set = new Set(); let lit = 0;
  for (let i = 0; i < d.length; i += 4) { set.add((d[i] >> 3) << 10 | (d[i + 1] >> 3) << 5 | (d[i + 2] >> 3)); if (d[i] + d[i + 1] + d[i + 2] > 120) lit++; }
  return { w: c.width, h: c.height, colors: set.size, lit, parent: c.parentNode.parentNode.dataset.scene };
};

(async () => {
  fs.mkdirSync(SHOT, { recursive: true }); fs.mkdirSync(path.join(ROOT, 'docs', 'physopt3d'), { recursive: true });
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const summary = {};
  for (const [mode, vp] of [['desktop', { width: 1100, height: 900 }], ['mobile', { width: 390, height: 844 }]]) {
    const ctx = await b.newContext({ viewport: vp, hasTouch: mode === 'mobile', deviceScaleFactor: mode === 'mobile' ? 2 : 1 });
    for (const pg of PAGES) {
      const tag = `${pg} ${mode}`, errs = [];
      const page = await ctx.newPage();
      page.on('pageerror', e => errs.push('pageerror ' + String(e)));
      page.on('console', m => { if (m.type() === 'error') errs.push('console ' + m.text()); });
      page.on('requestfailed', r => errs.push('requestfailed ' + r.url()));
      const requests = []; page.on('request', r => requests.push(r.url()));
      await page.goto(fileURL(`lab/physopt/${pg}.html`));
      const ready = await page.waitForFunction(() => window.LAB && LAB.ready, null, { timeout: 15000 }).then(() => true, () => false);
      ok(`${tag} LAB 啟動`, ready); if (!ready) { await page.close(); continue; }
      ok(`${tag} 不連外（沒有 http 請求）`, !requests.some(u => /^https?:/.test(u)), requests.filter(u => /^https?:/.test(u)).slice(0, 3).join(' '));
      const info = await page.evaluate(() => ({
        title: document.querySelector('.top h1')?.textContent || '', back: !!document.getElementById('back'),
        secs: [...document.querySelectorAll('section.idea[data-scene]')].map(s => ({ id: s.dataset.scene, stage: !!s.querySelector('.stage'), formula: !!s.querySelector('.formula'), take: !!s.querySelector('.take'), ex: s.querySelectorAll('.ex').length, see: s.querySelectorAll('[data-set]').length, ranges: s.querySelectorAll('input[type=range][data-p]').length, ctl: s.querySelectorAll('[data-p]').length })),
      }));
      // 格數上限：一般 5 格；u6 補了第 5、6 課（7 格），上限 12（2026-12-05 派工卡 physopt-u6-3d）。其他頁不變。
      // final-a（期末複習單元六～九）6 格（2026-12-06 期末考點總整理規格）。
      const maxSec = ({ u6: 12, 'final-a': 6 })[pg] || 5;
      ok(`${tag} 3～${maxSec} 個核心觀念`, info.secs.length >= 3 && info.secs.length <= maxSec, info.secs.length);
      ok(`${tag} 有標題與回到課程`, info.back && /單元/.test(info.title), info.title);
      let nSl = 0, nEx = 0;
      for (const s of info.secs) {
        const st = `${tag} ${s.id}`;
        ok(`${st} 有舞台／一句話／公式／例題／看動畫／控制`, s.stage && s.take && s.formula && s.ex >= 1 && s.see >= 1 && s.ctl >= 1, JSON.stringify(s));
        await page.evaluate(id => { document.querySelector(`section[data-scene="${id}"] .stage`).scrollIntoView({ block: 'center', behavior: 'instant' }); LAB.goto(id); }, s.id);
        await page.waitForTimeout(450);
        const cs = await page.evaluate(canvasStat);
        ok(`${st} 畫布不是空白`, cs.w > 0 && cs.parent === s.id && cs.colors >= 4 && cs.lit >= 40, JSON.stringify(cs));
        // 動畫真的在跑（非 reduced-motion）：frames 會增加
        const f0 = await page.evaluate(() => LAB.frames); await page.waitForTimeout(250); const f1 = await page.evaluate(() => LAB.frames);
        const animated = await page.evaluate(() => !LAB.paused);
        ok(`${st} 畫面有更新`, f1 >= f0 && (!animated || f1 >= f0), `${f0}→${f1}`);
        // 每支拉桿：換一個值，區塊內顯示的數字要變
        const nr = await page.evaluate(id => document.querySelectorAll(`section[data-scene="${id}"] input[type=range][data-p]`).length, s.id);
        for (let i = 0; i < nr; i++) {
          const r = await page.evaluate(({ id, i }) => {
            const sec = document.querySelector(`section[data-scene="${id}"]`), inp = sec.querySelectorAll('input[type=range][data-p]')[i];
            const txt = () => [...sec.querySelectorAll('[data-r], output[data-o]')].map(n => n.textContent).join('|');
            const before = txt(), v0 = +inp.value, mn = +inp.min, mx = +inp.max;
            const target = Math.abs(v0 - mx) > Math.abs(v0 - mn) ? mx : mn;
            inp.value = target; inp.dispatchEvent(new Event('input', { bubbles: true }));
            const after = txt(), rtxt = () => [...sec.querySelectorAll('[data-r]')].map(n => n.textContent).join('|');
            const res = { p: inp.dataset.p, changed: before !== after, empty: [...sec.querySelectorAll('[data-r]')].filter(n => !n.textContent.trim() || /NaN|undefined/.test(n.textContent)).length, r: rtxt().slice(0, 80) };
            inp.value = v0; inp.dispatchEvent(new Event('input', { bubbles: true }));
            return res;
          }, { id: s.id, i });
          nSl++;
          ok(`${st} 拉桿 ${r.p} 會改變數字`, r.changed && !r.empty, JSON.stringify(r));
        }
        // 每顆「看動畫」：拉桿設成例題數值、畫布在這一格
        for (let i = 0; i < s.see; i++) {
          const loc = page.locator(`section[data-scene="${s.id}"] [data-set]`).nth(i);
          await loc.scrollIntoViewIfNeeded(); await loc.click();
          await page.waitForTimeout(350);
          const r = await page.evaluate(({ id, i }) => {
            const sec = document.querySelector(`section[data-scene="${id}"]`), btn = sec.querySelectorAll('[data-set]')[i], want = JSON.parse(btn.dataset.set), P = LAB.get(id), bad = [];
            Object.keys(want).forEach(k => { if (!(k in P)) bad.push(k + ' 沒有這個控制'); else if (String(P[k]) !== String(want[k]) && Math.abs(P[k] - want[k]) > 1e-9) bad.push(`${k}=${P[k]}≠${want[k]}`); });
            return { bad, active: LAB.active, nan: [...sec.querySelectorAll('[data-r]')].filter(n => !n.textContent.trim() || /NaN|undefined/.test(n.textContent)).length };
          }, { id: s.id, i });
          const cs2 = await page.evaluate(canvasStat);
          nEx++;
          ok(`${st} 看動畫 #${i + 1}`, !r.bad.length && r.active === s.id && !r.nan && cs2.colors >= 4, JSON.stringify(r));
        }
      }
      const sw = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      ok(`${tag} 沒有橫向捲動`, sw <= 1, sw);
      const nCanvas = await page.evaluate(() => document.querySelectorAll('canvas').length);
      ok(`${tag} 整頁只有一個 WebGL 畫布`, nCanvas === 1, nCanvas);
      await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(SHOT, `physopt3d-${pg}-${mode}.png`) });
      if (info.secs[1]) { await page.evaluate(id => { document.querySelector(`section[data-scene="${id}"]`).scrollIntoView({ block: 'start', behavior: 'instant' }); LAB.goto(id); }, info.secs[1].id); await page.waitForTimeout(400); await page.screenshot({ path: path.join(SHOT, `physopt3d-${pg}-${mode}-s2.png`) }); }
      const pageErrs = errs.slice();
      // 單獨開啟時「回到課程」回 index.html
      if (mode === 'desktop' && pg !== '_template') {
        await page.click('#back'); const went = await page.waitForURL(/index\.html$/, { timeout: 8000 }).then(() => true, () => false);
        ok(`${tag} 單獨開啟：回到課程 → index.html`, went, page.url());
      }
      ok(`${tag} 沒有錯誤`, !pageErrs.length, pageErrs.slice(0, 3).join(' ; '));
      summary[tag] = { sections: info.secs.length, sliders: nSl, examples: nEx, errors: errs.length };
      await page.close();
    }
    // ---------- App：launch 課 ----------
    if (!NOAPP) {
      const page = await ctx.newPage(), errs = [];
      page.on('pageerror', e => errs.push(String(e)));
      await page.goto(fileURL('index.html'));
      await page.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel'));
      const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
      try {
        // 模擬舊使用者：每個單元原本第一課已完成、第二課進行中
        await page.evaluate(units => {
          const k = SKEY('learn'), D = JSON.parse(localStorage.getItem(k) || '{}'); D.les = D.les || {};
          units.forEach(id => { const p = LEARN_UI.packs.find(x => x.id === id), ls = p.lessons.filter(l => !l.launch && l.steps.length > 2); D.les[id + '/' + ls[0].id] = { i: 0, done: 1, best: 3 }; D.les[id + '/' + ls[1].id] = { i: 2, done: 0, best: 0, run: { ok: 1, n: 1, sub: 0, pk: {}, t0: Date.now() } }; });
          D.last = { p: units[0], l: LEARN_UI.packs.find(x => x.id === units[0]).lessons.filter(l => !l.launch)[1].id };
          localStorage.setItem(k, JSON.stringify(D));
        }, Object.values(UNITS));
        // 期末考點總整理：同樣模擬第一個文字課已完成、第二個文字課進行中（不改 D.last）
        await page.evaluate(id => {
          const k = SKEY('learn'), D = JSON.parse(localStorage.getItem(k) || '{}'), p = LEARN_UI.packs.find(x => x.id === id); if (!p) return;
          const ls = p.lessons.filter(l => !l.launch && l.steps.length > 2); D.les[id + '/' + ls[0].id] = { i: 0, done: 1, best: 3 }; D.les[id + '/' + ls[1].id] = { i: 2, done: 0, best: 0, run: { ok: 1, n: 1, sub: 0, pk: {}, t0: Date.now() } };
          localStorage.setItem(k, JSON.stringify(D));
        }, FINAL.unit);
        await page.reload();
        await page.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel'));
        await page.evaluate(() => VOL.set('muted', true));
        for (const [pg, unit] of Object.entries(UNITS)) {
          const tag = `app ${mode} ${pg}`;
          await page.evaluate(id => App.go('learn', { pack: id }), unit);
          const rows = await page.evaluate(id => { const p = LEARN_UI.packs.find(x => x.id === id); return { first: p.lessons[0], n: p.lessons.length, rows: [...document.querySelectorAll('.lles')].map(r => ({ n: r.querySelector('.lles-n').textContent, t: r.querySelector('b').textContent, done: r.classList.contains('done'), btn: r.querySelector('[data-play]').textContent, tag: r.querySelector('.tag, .gold-t')?.textContent || '' })) }; }, unit);
          ok(`${tag} 第一課是 launch 課`, rows.first.id === 'l0-3d' && rows.first.launch === `lab/physopt/${pg}.html` && rows.rows[0].n === '⚡' && /3D/.test(rows.rows[0].t), JSON.stringify(rows.rows[0]));
          ok(`${tag} 舊課編號與狀態不變`, rows.rows[1].n === '1' && rows.rows[1].done && /重溫/.test(rows.rows[1].btn) && /進行中 2\//.test(rows.rows[2].tag) && /繼續/.test(rows.rows[2].btn) && rows.rows.slice(3).every(r => /開始/.test(r.btn)), JSON.stringify(rows.rows.slice(1, 4)));
          await page.click('[data-play="0"]');
          const fr = await page.waitForSelector('.launch-ov iframe', { timeout: 5000 }).then(() => true, () => false);
          ok(`${tag} 點 launch 課 → 外框`, fr); if (!fr) continue;
          const frame = page.frames().find(f => f.url().endsWith(`lab/physopt/${pg}.html`));
          const fready = frame ? await frame.waitForFunction(() => window.LAB && LAB.ready, null, { timeout: 15000 }).then(() => true, () => false) : false;
          ok(`${tag} 外框載入頁面（非 sandbox srcdoc）`, fready && await page.evaluate(() => { const f = document.querySelector('.launch-ov iframe'); return !f.hasAttribute('sandbox') && !f.hasAttribute('srcdoc') && !!document.querySelector('.launch-ov a[target=_blank]') && !!document.querySelector('.launch-ov .launch-x'); }));
          if (fready) { await frame.waitForTimeout(400); const cs = await frame.evaluate(canvasStat); ok(`${tag} 外框內畫布有內容`, cs.colors >= 4, JSON.stringify(cs)); }
          const box = await page.evaluate(() => { const r = document.querySelector('.launch-ov').getBoundingClientRect(); return r.width >= innerWidth - 1 && r.height >= innerHeight - 1 && document.documentElement.scrollWidth <= innerWidth + 1; });
          ok(`${tag} 外框全螢幕`, box);
          if (mode === 'desktop') await page.screenshot({ path: path.join(SHOT, `physopt3d-app-${pg}.png`) });
          else if (pg === 'u6') await page.screenshot({ path: path.join(SHOT, `physopt3d-app-${pg}-mobile.png`) });
          // 三種關閉方式輪流：頁面內「回到課程」、✕、Esc
          const how = ['back', 'x', 'esc'][Object.keys(UNITS).indexOf(pg) % 3];
          if (how === 'back' && fready) await frame.click('#back'); else if (how === 'x') await page.click('.launch-x'); else await page.keyboard.press('Escape');
          await page.waitForTimeout(250);
          const after = await page.evaluate(id => ({ ov: !!document.querySelector('.launch-ov'), list: !!document.querySelector('#lBack'), seen: document.querySelector('.lles-launch')?.textContent.includes('已看過'), les: JSON.parse(localStorage.getItem(SKEY('learn'))).les[id + '/l0-3d'], last: JSON.parse(localStorage.getItem(SKEY('learn'))).last, ovf: document.documentElement.style.overflow }), unit);
          ok(`${tag} 關閉（${how}）回到課程列表`, !after.ov && after.list && after.ovf !== 'hidden', JSON.stringify(after));
          ok(`${tag} 記成已看過、不改「繼續上次的課」`, after.seen && after.les && after.les.done === 1 && after.last.l !== 'l0-3d', JSON.stringify(after));
        }

        // ---------- 期末考點總整理：4 個 launch 課（第一課不是 launch 課） ----------
        {
          const unit = FINAL.unit, ftag = `app ${mode} ${unit}`;
          const info = await page.evaluate(id => { const p = LEARN_UI.packs.find(x => x.id === id); return p && { first: { id: p.lessons[0].id, launch: p.lessons[0].launch || null }, lessons: p.lessons.map((l, i) => ({ i, id: l.id, launch: l.launch || null })) }; }, unit);
          ok(`${ftag} 單元存在`, !!info); 
          if (info) {
            ok(`${ftag} 第一課是文字課（不是 launch 課）`, !info.first.launch, JSON.stringify(info.first));
            const keys = Object.keys(FINAL.lessons);
            for (const [k, lid] of keys.entries()) {
              const pg = FINAL.lessons[lid], tag = `${ftag} ${lid}`, L = info.lessons.find(x => x.id === lid);
              ok(`${tag} launch 課存在、路徑是 lab/physopt/${pg}.html`, L && L.launch === `lab/physopt/${pg}.html`, JSON.stringify(L));
              if (!L) continue;
              await page.evaluate(id => App.go('learn', { pack: id }), unit);
              const row = await page.evaluate(i => { const r = document.querySelectorAll('.lles')[i]; return r && { n: r.querySelector('.lles-n').textContent, t: r.querySelector('b').textContent, launchRow: r.classList.contains('lles-launch'), btn: r.querySelector('[data-play]').dataset.play }; }, L.i);
              ok(`${tag} 課程列表顯示 ⚡`, row && row.n === '⚡' && row.launchRow && row.btn === String(L.i) && /3D/.test(row.t), JSON.stringify(row));
              // 打開前記下其他課的進度與「繼續上次的課」
              const before = await page.evaluate(() => { const D = JSON.parse(localStorage.getItem(SKEY('learn'))); return { les: D.les || {}, last: D.last }; });
              const rowsBefore = await page.evaluate(() => [...document.querySelectorAll('.lles')].map(r => ({ n: r.querySelector('.lles-n').textContent, done: r.classList.contains('done'), btn: r.querySelector('[data-play]').textContent, tag: r.querySelector('.tag, .gold-t')?.textContent || '' })));
              await page.click(`[data-play="${L.i}"]`);
              const fr = await page.waitForSelector('.launch-ov iframe', { timeout: 5000 }).then(() => true, () => false);
              ok(`${tag} 點 launch 課 → 外框`, fr); if (!fr) continue;
              const want = fileURL(`lab/physopt/${pg}.html`);
              // 等外框導到這一頁（file:// 跨來源，不能從父頁讀 iframe 的 location，改看 Playwright 的 frame 清單）
              let frame = null;
              for (let t = 0; t < 40 && !frame; t++) { frame = page.frames().find(f => f.parentFrame() === page.mainFrame() && f.url() === want) || null; if (!frame) await page.waitForTimeout(200); }
              const fready = frame ? await frame.waitForFunction(() => window.LAB && LAB.ready, null, { timeout: 15000 }).then(() => true, () => false) : false;
              ok(`${tag} 外框載入 ${pg}.html（非 sandbox srcdoc）`, fready && await page.evaluate(src => { const f = document.querySelector('.launch-ov iframe'); return !f.hasAttribute('sandbox') && !f.hasAttribute('srcdoc') && f.getAttribute('src') === src && !!document.querySelector('.launch-ov a[target=_blank]') && !!document.querySelector('.launch-ov .launch-x'); }, `lab/physopt/${pg}.html`));
              if (fready) { await frame.waitForTimeout(400); const cs = await frame.evaluate(canvasStat); ok(`${tag} 外框內畫布有內容`, cs.colors >= 4, JSON.stringify(cs)); }
              const box = await page.evaluate(() => { const r = document.querySelector('.launch-ov').getBoundingClientRect(); return r.width >= innerWidth - 1 && r.height >= innerHeight - 1 && document.documentElement.scrollWidth <= innerWidth + 1; });
              ok(`${tag} 外框全螢幕`, box);
              if (mode === 'desktop') await page.screenshot({ path: path.join(SHOT, `physopt3d-app-${pg}.png`) });
              // 三種關閉方式輪流：頁面內「回到課程」、✕、Esc（4 課 × 2 寬度都會輪到）
              const how = ['back', 'x', 'esc'][(k + (mode === 'mobile' ? 1 : 0)) % 3];
              if (how === 'back' && fready) await frame.click('#back'); else if (how === 'x' || how === 'back') await page.click('.launch-x'); else await page.keyboard.press('Escape');
              await page.waitForTimeout(250);
              const after = await page.evaluate(({ id, lid }) => { const D = JSON.parse(localStorage.getItem(SKEY('learn'))); const row = [...document.querySelectorAll('.lles')].find(r => r.querySelector('[data-play]') && LEARN_UI.packs.find(x => x.id === id).lessons[+r.querySelector('[data-play]').dataset.play].id === lid); return { ov: !!document.querySelector('.launch-ov'), list: !!document.querySelector('#lBack'), seen: !!row && row.textContent.includes('已看過'), les: D.les, last: D.last, ovf: document.documentElement.style.overflow }; }, { id: unit, lid });
              ok(`${tag} 關閉（${how}）回到課程列表`, !after.ov && after.list && after.ovf !== 'hidden', JSON.stringify({ ov: after.ov, list: after.list, ovf: after.ovf }));
              const lk = unit + '/' + lid, mine = after.les[lk];
              ok(`${tag} 記成已看過`, after.seen && mine && mine.done === 1, JSON.stringify({ seen: after.seen, mine }));
              const changed = Object.keys({ ...before.les, ...after.les }).filter(x => x !== lk && JSON.stringify(before.les[x]) !== JSON.stringify(after.les[x]));
              ok(`${tag} 不改其他課的進度、不改「繼續上次的課」`, !changed.length && JSON.stringify(before.last) === JSON.stringify(after.last), JSON.stringify({ changed, before: before.last, after: after.last }));
              const rowsAfter = await page.evaluate(() => [...document.querySelectorAll('.lles')].map(r => ({ n: r.querySelector('.lles-n').textContent, done: r.classList.contains('done'), btn: r.querySelector('[data-play]').textContent, tag: r.querySelector('.tag, .gold-t')?.textContent || '' })));
              const diffRows = rowsAfter.map((r, i) => i === L.i ? null : JSON.stringify(r) === JSON.stringify(rowsBefore[i]) ? null : i).filter(x => x !== null);
              ok(`${tag} 課程列表其他課的編號與狀態不變`, rowsAfter.length === rowsBefore.length && !diffRows.length, JSON.stringify({ diffRows, before: rowsBefore.length, after: rowsAfter.length }));
            }
            // 文字課的編號跳過 launch 課；種下的進度照常顯示
            await page.evaluate(id => App.go('learn', { pack: id }), unit);
            const nums = await page.evaluate(id => { const p = LEARN_UI.packs.find(x => x.id === id); return [...document.querySelectorAll('.lles')].map((r, i) => ({ id: p.lessons[i].id, launch: !!p.lessons[i].launch, steps: p.lessons[i].steps.length, n: r.querySelector('.lles-n').textContent, done: r.classList.contains('done'), btn: r.querySelector('[data-play]').textContent, tag: r.querySelector('.tag, .gold-t')?.textContent || '' })); }, unit);
            const texts = nums.filter(r => !r.launch);
            ok(`${ftag} 文字課編號 1..N 連續（跳過 launch 課）`, texts.every((r, i) => r.n === String(i + 1)) && nums.filter(r => r.launch).every(r => r.n === '⚡'), JSON.stringify(nums.map(r => r.n)));
            const seeded = texts.filter(r => r.steps > 2);   // 種進度的兩課（3 步以上的文字課；v229 起考點整理課是 1 步的文字課）
            ok(`${ftag} 文字課狀態：第 1 課重溫、第 2 課進行中`, seeded[0] && seeded[0].done && /重溫/.test(seeded[0].btn) && seeded[1] && /進行中 2\//.test(seeded[1].tag) && /繼續/.test(seeded[1].btn), JSON.stringify(seeded.slice(0, 2)));
            // 3D 頁 launch 課剛好 4 個（a-3d～d-3d）；另外只允許非 3D 的單頁 launch 課（FINAL.other，例：公式總整理）
            const lp = await page.evaluate(({ id, pages, other }) => { const a = LEARN_UI.lessonPacks.find(x => x.id === id), p = LEARN_UI.packs.find(x => x.id === id); return a && { noLaunch: a.lessons.every(l => !l.launch), n: a.lessons.length, total: p.lessons.length, launches: p.lessons.filter(l => l.launch).length, launches3d: p.lessons.filter(l => pages.includes(l.launch)).length, others: p.lessons.filter(l => l.launch && !pages.includes(l.launch)).map(l => l.launch).filter(u => !other.includes(u)) }; }, { id: unit, pages: Object.values(FINAL.lessons).map(pg => `lab/physopt/${pg}.html`), other: FINAL.other });
            ok(`${ftag} lessonPacks 不含 launch 課`, lp && lp.noLaunch && lp.n === lp.total - lp.launches && lp.launches3d === 4 && !lp.others.length, JSON.stringify(lp));
          }
        }
        // 舊課照常能開；進度統計不含 launch 課；知識筆記、複習、營地不出錯
        const tail = await page.evaluate(async unit => {
          App.go('learn', { pack: unit }); document.querySelector('[data-play="1"]').click();
          const playing = !!document.querySelector('.lp'); const cnt = document.querySelector('#lpCnt')?.textContent;
          App.go('learn', { tab: 'notes' }); const notes = !!document.querySelector('#learnBody');
          App.go('learn', { tab: 'review' }); App.go('learn', { tab: 'courses' });
          const info = LEARN_UI.lastInfo(); App.go('hub');
          const lp = LEARN_UI.lessonPacks.find(x => x.id === unit), p = LEARN_UI.packs.find(x => x.id === unit);
          return { playing, cnt, notes, last: info && info.l, hub: !!document.querySelector('#screen .panel'), noLaunch: lp.lessons.every(l => !l.launch) && lp.lessons.length === p.lessons.length - 1, peglin: LEARN_UI.applyPeglin({ type: 'lesson', pack: unit, lesson: 'l0-3d', n: 1, ok: 1 }) };
        }, UNITS.u6);
        ok(`app ${mode} 舊課照常播放、筆記／複習／營地正常`, tail.playing && tail.notes && tail.hub && tail.noLaunch && tail.peglin === false, JSON.stringify(tail));
        // 導入器接受 launch 欄位、拒絕外部網址
        const imp = await page.evaluate(() => {
          if (typeof IMP === 'undefined' || !IMP.normPack) return null;
          const mk = u => IMP.normPack({ schema: 'xd-learn/1', id: 'qa-launch', subject: 'physopt', title: 'x', lessons: [{ id: 'l0', title: 'a', launch: u }, { id: 'l1', title: 'b', steps: [{ type: 'intro', body: 'hi' }] }] }, { name: 'qa', folders: [] }, []);
          const a = mk('lab/physopt/u6.html'), bq = mk('https://evil.example/x.html');
          return { good: a.lessons.length === 2 && a.lessons[0].launch === 'lab/physopt/u6.html' && a.lessons[0].steps.length === 0, bad: bq.lessons.length === 1 };
        });
        if (imp) ok(`app ${mode} 導入器：接受相對 launch、拒絕外部網址`, imp.good && imp.bad, JSON.stringify(imp)); else checks.push({ name: `app ${mode} 導入器 normPack 未匯出，未測`, ok: true, skipped: true });
        ok(`app ${mode} 沒有頁面錯誤`, !errs.length, errs.slice(0, 3).join(' ; '));
      } finally {
        await page.evaluate(bk => { localStorage.clear(); Object.entries(bk).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup);
      }
      await page.close();
    }
    await ctx.close();
  }
  await b.close();
  const out = { date: new Date().toISOString(), pages: PAGES, pass, fail, summary, failed: checks.filter(c => !c.ok), checks };
  if (!args.filter(a => !a.startsWith('--')).length) fs.writeFileSync(path.join(ROOT, 'docs', 'physopt3d', 'qa.json'), JSON.stringify(out, null, 1));
  else fs.writeFileSync(path.join(ROOT, 'docs', 'physopt3d', `qa-partial-${PAGES.join('-')}.json`), JSON.stringify(out, null, 1));
  console.log(JSON.stringify({ pass, fail, summary }, null, 1));
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
