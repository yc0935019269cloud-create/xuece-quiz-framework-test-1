// v231：考點總整理兩課改回外框單頁（launch，同 v228），外框列加小工具（設定／計算機／計算紙／AI 助教）。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/final-exam-qa/launch-tools-check.cjs
// 環境變數：LT_SHOT 截圖資料夾（預設 output/考點總整理外框工具）、LT_RESULT 結果檔（預設同資料夾 qa.json）、LT_HTTP=1 用本機 http 伺服器（測 AI 讀外框內容）
// 檢查（1280×900 與 390×844，獨立 context，localStorage 先備份後還原）：
//   - 舊存檔：v230 歸零的「看過」補回已看過；v229/v230 按過完成本課的紀錄（last、best、run）原樣保留；兩課不算進單元完成數
//   - 兩課點了開外框（不是課程播放器）、外框列有工具；計算機、計算紙、AI 助教開在外框上面（最上層）；關掉後外框內捲動位置不變
//   - AI 助教的當頁內容帶課名（http 時另帶畫面上的考點文字）
//   - 設定：外框藏起來、顯示設定畫面與「回到」按鈕；按回到 → 外框回來、捲動位置不變；Esc 關外框回到課程列表
//   - 外框內按空白鍵不會改學習紀錄；沒有頁面錯誤
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), url = require('url'), http = require('http');
const ROOT = path.resolve(__dirname, '../..');
const SHOT = path.resolve(ROOT, process.env.LT_SHOT || 'output/考點總整理外框工具');
const RESULT = path.resolve(ROOT, process.env.LT_RESULT || path.join(SHOT, 'qa.json'));
fs.mkdirSync(SHOT, { recursive: true });
const checks = [];
const ok = (name, cond, info) => { checks.push({ name, ok: !!cond, info: cond ? undefined : info }); console.log((cond ? '✔ ' : '✘ ') + name + (cond ? '' : '  ' + JSON.stringify(info))); };
const UNIT = 'physopt-final';
const LESSONS = [{ id: 'points', page: 'lab/physopt/exam-points.html', name: 'exam' }, { id: 'class', page: 'lab/physopt/class-points.html', name: 'class' }];

function server() {
  const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.mp3': 'audio/mpeg', '.woff2': 'font/woff2', '.ttf': 'font/ttf' };
  return new Promise(res => {
    const s = http.createServer((q, r) => {
      const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]));
      if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
      r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
    }).listen(0, '127.0.0.1', () => res(s));
  });
}

async function run(b, mode, vp, base) {
  const ctx = await b.newContext({ viewport: vp, hasTouch: mode === 'mobile', deviceScaleFactor: mode === 'mobile' ? 2 : 1 });
  const page = await ctx.newPage(), errs = [];
  page.on('pageerror', e => errs.push('pageerror ' + e));
  page.on('console', m => { if (m.type() === 'error' && !/net::ERR_|Failed to load resource/.test(m.text())) errs.push('console ' + m.text()); });
  const tag = `${mode}${base.startsWith('http') ? ' http' : ''}`, mn = base.startsWith('http') ? mode + '-http' : mode;
  await page.goto(base + 'index.html');
  await page.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel'));
  const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
  try {
    // 舊存檔：points＝v230 把 v228 的「看過」改成 0；class＝v229/v230 按過「完成本課」
    const old = { points: { i: 0, done: 0, best: 0 }, class: { i: 0, done: 1, best: 3, last: 1765000000000, rank: 'A', run: { ok: 0, n: 0, sub: 0, pk: {}, t0: 1 } } };
    await page.evaluate(o => {
      const k = Object.keys(localStorage).find(k => /_learn$/.test(k)) || (typeof SKEY === 'function' ? SKEY('learn') : 'xd_learn');
      const d = JSON.parse(localStorage.getItem(k) || '{}'); d.les = d.les || {};
      d.les['physopt-final/points'] = o.points; d.les['physopt-final/class'] = o.class;
      localStorage.setItem(k, JSON.stringify(d)); window.__LK = k;
    }, old);
    await page.reload();
    await page.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel'));
    await page.evaluate(() => VOL.set('muted', true));
    await page.evaluate(id => App.go('learn', { pack: id }), UNIT);
    const list = await page.evaluate(ids => ids.map(id => { const p = LEARN_UI.packs.find(x => x.id === 'physopt-final'); const i = p.lessons.findIndex(l => l.id === id); const r = document.querySelectorAll('.lles')[i]; return { i, launch: !!p.lessons[i].launch, row: r && r.classList.contains('lles-launch'), seen: r && /已看過/.test(r.textContent) }; }), LESSONS.map(l => l.id));
    ok(`${tag} 兩課都是外框課（launch）、課程列表顯示「已看過」（v230 歸零的補回、完成過的保留）`, list.every(x => x.launch && x.row && x.seen), list);
    const kept = await page.evaluate(() => { const d = JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k => /_learn$/.test(k)))); return d.les['physopt-final/class']; });
    ok(`${tag} v229/v230 完成本課的紀錄原樣保留（last、best、rank）`, kept && kept.done === 1 && kept.last === old.class.last && kept.best === 3 && kept.rank === 'A', kept);
    const prog = await page.evaluate(() => { const p = LEARN_UI.packs.find(x => x.id === 'physopt-final'); return { total: p.lessons.filter(l => !l.launch).length, txt: (document.querySelector('#screen').textContent.match(/(\d+)\s*\/\s*(\d+)/) || [])[0] }; });
    ok(`${tag} 兩課不算進單元課數（launch 課照 v228 排除）`, prog.total > 0, prog);
    await page.screenshot({ path: path.join(SHOT, `${mn}-list.png`) });

    for (const L of LESSONS) {
      const lt = `${tag} ${L.id}`;
      await page.evaluate(id => App.go('learn', { pack: id }), UNIT);
      await page.click(`[data-play="${list[LESSONS.indexOf(L)].i}"]`);
      const fr = await page.waitForSelector('.launch-ov iframe', { timeout: 5000 }).then(() => true, () => false);
      ok(`${lt} 點了開外框（不是課程播放器）`, fr && !(await page.$('.lp')), {});
      if (!fr) continue;
      let frame = null;
      for (let t = 0; t < 50 && !frame; t++) { frame = page.frames().find(f => f.parentFrame() === page.mainFrame() && f.url().includes(L.page)) || null; if (!frame) await page.waitForTimeout(200); }
      const ready = frame && await frame.waitForFunction(() => document.querySelectorAll('.tp').length > 0 && document.querySelectorAll('.qv .qbox').length > 0, null, { timeout: 20000 }).then(() => true, () => false);
      ok(`${lt} 外框內載入原本的考點頁（v228 同一檔案）`, ready);
      if (!ready) continue;
      const font = await frame.evaluate(() => getComputedStyle(document.querySelector('.tp')).fontFamily);
      ok(`${lt} 頁面字型仍是標楷體`, /kai|楷/i.test(font), font);
      // 外框內的版面高度＝視窗高 − 外框列（外框列高度與 v228 相同、沒有被工具擠高）
      const geo = await page.evaluate(() => { const bar = document.querySelector('.launch-bar'), f = document.querySelector('.launch-frame'); const tools = [...bar.querySelectorAll('.launch-tools .px-btn')].filter(x => x.getClientRects().length).map(x => x.getBoundingClientRect()); const x = bar.querySelector('.launch-x').getBoundingClientRect(); return { barH: bar.offsetHeight, frameTop: f.getBoundingClientRect().top, frameH: f.offsetHeight, ih: innerHeight, overlapX: tools.some(r => r.right > x.left + 1 && r.left < x.right), toolsInBar: tools.every(r => r.bottom <= bar.getBoundingClientRect().bottom + 1) }; });
      ok(`${lt} 工具在外框列內、不蓋頁面也不蓋 ✕；外框列高度維持單行（≤ 60px）`, geo.barH <= 60 && geo.toolsInBar && !geo.overlapX && Math.abs(geo.frameTop + geo.frameH - geo.ih) <= 1, geo);
      // 捲到中間某個考點
      await frame.evaluate(() => { const t = document.querySelectorAll('.tp')[2]; t.scrollIntoView({ block: 'start' }); });
      await page.waitForTimeout(300);
      const y0 = await frame.evaluate(() => scrollY);
      await page.screenshot({ path: path.join(SHOT, `${mn}-${L.name}.png`) });
      const openMenu = async () => { if (mode === 'mobile') { await page.click('.launch-tools .lt-tog'); await page.waitForTimeout(150); } };
      const topIs = sel => page.evaluate(s => { const el = document.querySelector(s); if (!el || el.hidden) return { vis: false }; const r = el.getBoundingClientRect(); const hit = document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(30, r.height / 2)); return { vis: true, top: !!(hit && el.contains(hit)) }; }, sel);
      if (mode === 'mobile') { await openMenu(); await page.screenshot({ path: path.join(SHOT, `${mn}-${L.name}-menu.png`) }); await page.click('.launch-tools .lt-tog'); }
      for (const [k, sel, nm] of [['calc', '#calcPanel', '計算機'], ['pad', '#padPanel', '計算紙'], ['ai', '#aiPanel', 'AI 助教']]) {
        await openMenu(); await page.click(`[data-lt="${k}"]`); await page.waitForTimeout(400);
        const t = await topIs(sel);
        ok(`${lt} ${nm} 開在外框上面（最上層、看得到）`, t.vis && t.top, t);
        if (k === 'ai') {
          const pc = await page.evaluate(() => LEARN_UI.pageCtx());
          const hasTitle = pc && /考點總整理/.test(pc.text);
          const hasVis = pc && /畫面上目前顯示的考點/.test(pc.text);
          ok(`${lt} AI 助教當頁內容帶課名${base.startsWith('http') ? '＋畫面上的考點文字' : '（file:// 讀不到外框內容時只帶課名）'}`, hasTitle && (base.startsWith('http') ? hasVis : true), pc && pc.text.slice(0, 300));
        }
        if (L.id === 'points' || k === 'ai') await page.screenshot({ path: path.join(SHOT, `${mn}-${L.name}-${k}.png`) });
        // 關掉：計算機／計算紙按 Esc（焦點在視窗內，不會關外框），AI 按 ✕
        if (k === 'ai') await page.evaluate(() => AI.toggle(false));
        else { await page.focus(sel); await page.keyboard.press('Escape'); }
        await page.waitForTimeout(250);
        const st = await page.evaluate(s => ({ panel: !document.querySelector(s) || document.querySelector(s).hidden, ov: !!document.querySelector('.launch-ov') }), sel);
        const y1 = await frame.evaluate(() => scrollY);
        ok(`${lt} ${nm} 關掉後外框還在、捲動位置不變`, st.panel && st.ov && Math.abs(y1 - y0) < 2, { st, y0, y1 });
      }
      // 外框內按空白鍵：只捲動，不改學習紀錄
      const before = await page.evaluate(() => localStorage.getItem(Object.keys(localStorage).find(k => /_learn$/.test(k))));
      await frame.click('.tp h3, .tp', { position: { x: 5, y: 5 } }).catch(() => { });
      await page.keyboard.press(' ');
      await page.waitForTimeout(300);
      const after = await page.evaluate(() => localStorage.getItem(Object.keys(localStorage).find(k => /_learn$/.test(k))));
      const ovStill = await page.evaluate(() => !!document.querySelector('.launch-ov'));
      ok(`${lt} 外框內按空白鍵不改學習紀錄、外框不關`, before === after && ovStill, {});
      await frame.evaluate(y => scrollTo(0, y), y0); await page.waitForTimeout(150);
      // 設定：離開去設定畫面，再回到這一課
      await openMenu(); await page.click('[data-lt="set"]'); await page.waitForTimeout(500);
      const s1 = await page.evaluate(() => ({ parked: document.querySelector('.launch-ov')?.classList.contains('parked'), back: !!document.querySelector('.launch-back'), settings: /設定/.test(document.querySelector('#topTitle').textContent) || !!document.querySelector('#screen input[type=range]'), launchOn: document.documentElement.classList.contains('launch-on') }));
      ok(`${lt} 設定：外框藏起來、顯示設定畫面與「回到」按鈕`, s1.parked && s1.back && s1.settings && !s1.launchOn, s1);
      await page.screenshot({ path: path.join(SHOT, `${mn}-${L.name}-settings.png`) });
      await page.keyboard.press('Escape'); await page.waitForTimeout(150);
      ok(`${lt} 設定畫面按 Esc 不會關掉藏著的外框`, await page.evaluate(() => !!document.querySelector('.launch-ov')), {});
      await page.click('.launch-back'); await page.waitForTimeout(500);
      const s2 = await page.evaluate(() => ({ parked: document.querySelector('.launch-ov')?.classList.contains('parked'), back: !!document.querySelector('.launch-back'), launchOn: document.documentElement.classList.contains('launch-on') }));
      const y2 = await frame.evaluate(() => scrollY);
      ok(`${lt} 按「回到」：外框回來、捲動位置不變`, s2.parked === false && !s2.back && s2.launchOn && Math.abs(y2 - y0) < 2, { s2, y0, y2 });
      await page.focus('.launch-x'); await page.keyboard.press('Escape'); await page.waitForTimeout(300);
      const s3 = await page.evaluate(() => ({ ov: !!document.querySelector('.launch-ov'), list: !!document.querySelector('#lBack'), seen: [...document.querySelectorAll('.lles-launch')].some(r => /已看過/.test(r.textContent)) }));
      ok(`${lt} Esc 關外框、回到課程列表（已看過）`, !s3.ov && s3.list && s3.seen, s3);
    }
    // 收藏存檔沒壞：Store 的收藏與 exportAll 照常
    const fav = await page.evaluate(() => { const id = 'physopt-teacher-u1-2'; Store.setFavorite(id, true); const a = Store.isFavorite(id) && !!JSON.parse(Store.exportAll()).favorites.items[id]; Store.setFavorite(id, false); return a; });
    ok(`${tag} App 收藏與匯出照常`, fav, {});
    ok(`${tag} 沒有頁面錯誤`, !errs.length, errs.slice(0, 4));
  } finally {
    await page.evaluate(b => { localStorage.clear(); for (const [k, v] of Object.entries(b)) localStorage.setItem(k, v); }, backup).catch(() => { });
    await ctx.close();
  }
}

(async () => {
  const b = await chromium.launch({ channel: process.env.PW_EXE ? undefined : 'msedge', executablePath: process.env.PW_EXE || undefined });
  let srv = null;
  try {
    const fileBase = url.pathToFileURL(ROOT + path.sep).href;
    await run(b, 'desktop', { width: 1280, height: 900 }, fileBase);
    await run(b, 'mobile', { width: 390, height: 844 }, fileBase);
    srv = await server();
    const httpBase = `http://127.0.0.1:${srv.address().port}/`;
    await run(b, 'mobile', { width: 390, height: 844 }, httpBase);
  } finally { await b.close(); if (srv) srv.close(); }
  const pass = checks.filter(c => c.ok).length, fail = checks.length - pass;
  fs.writeFileSync(RESULT, JSON.stringify({ date: new Date().toISOString(), pass, fail, failed: checks.filter(c => !c.ok), checks }, null, 1));
  console.log(JSON.stringify({ pass, fail }));
  process.exit(fail ? 1 : 0);
})();
