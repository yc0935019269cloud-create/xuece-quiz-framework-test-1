// 公式總整理單一頁面（lab/physopt/formula-sheet.html）與 physopt-final 的 launch 課檢查。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/final-exam-qa/formula-check.cjs [--no-app]
// 環境變數（用假資料測試時才需要）：
//   FORMULA_SRC    片段資料夾（預設 tools/final-exam-qa/formula）
//   FORMULA_HTML   網頁（預設 lab/physopt/formula-sheet.html）
//   FORMULA_SHOT   截圖資料夾（預設 output/公式總整理）
//   FORMULA_RESULT 結果檔（預設 docs/期末考點總整理/formula-qa.json）
// 檢查（file://，1280×900 與 390×844，獨立 context）：
//   - 頁面：無 console／頁面錯誤、無橫向捲動、卡片數＝JSON 條數（逐節）、老師節在最前、公式框不超出視窗、沒有空白公式框、
//     分數有分子分母、目錄錨點存在且點了會捲到並高亮、搜尋／無結果提示／清空、兩個切換鈕（含存回 localStorage）、★ 與「不用背」徽章數；
//   - 列印（emulateMedia print）：工具列與目錄隱藏、過濾中的卡片也全部顯示、白底；輸出 PDF 並回報頁數；
//   - App：physopt-final 課程列表有這一課、在 l1 之後；點了開外框、頁面載入、按「← 回到課程」關外框（App 的 localStorage 先備份後還原）。
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), url = require('url');
const ROOT = path.resolve(__dirname, '..', '..');
const SRC = path.resolve(ROOT, process.env.FORMULA_SRC || 'tools/final-exam-qa/formula');
const HTML = path.resolve(ROOT, process.env.FORMULA_HTML || 'lab/physopt/formula-sheet.html');
const SHOT = path.resolve(ROOT, process.env.FORMULA_SHOT || 'output/公式總整理');
const RESULT = path.resolve(ROOT, process.env.FORMULA_RESULT || 'docs/期末考點總整理/formula-qa.json');
const NOAPP = process.argv.includes('--no-app');
const UNIT = 'physopt-final', LESSON = 'formula', LAUNCH = 'lab/physopt/formula-sheet.html';
const ORDER = ['00-teacher', 'u6', 'u7', 'u8', 'u9', 'u10', 'u11', 'u12'];
const fileURL = p => url.pathToFileURL(p).href;
const checks = []; let pass = 0, fail = 0;
const ok = (name, cond, info) => { checks.push({ name, ok: !!cond, info: cond ? undefined : info }); cond ? pass++ : (fail++, console.log('FAIL', name, info === undefined ? '' : (typeof info === 'string' ? info : JSON.stringify(info)).slice(0, 400))); };

// 讀 JSON 片段，算出預期數字
const DATA = ORDER.map(n => path.join(SRC, n + '.json')).filter(p => fs.existsSync(p)).map(p => JSON.parse(fs.readFileSync(p, 'utf8')));
const items = d => d.groups.flatMap(g => g.items);
const EXP = {
  secs: DATA.map(d => ({ sec: d.section, n: items(d).length })),
  total: DATA.reduce((s, d) => s + items(d).length, 0),
  star: DATA.reduce((s, d) => s + items(d).filter(i => (i.star || 0) > 0).length, 0),
  skip: DATA.reduce((s, d) => s + items(d).filter(i => i.skip).length, 0),
};
// 搜尋用關鍵字：找一個只出現在部分條目名稱裡的詞
const allItems = DATA.flatMap(items);
const KEYWORD = (() => {
  for (const it of allItems) {
    const name = it.name.replace(/[（(].*$/, '').trim();
    for (const len of [4, 3, 2]) for (let i = 0; i + len <= name.length; i++) {
      const w = name.slice(i, i + len); if (/\s/.test(w)) continue;
      const hit = allItems.filter(x => [x.name, x.plain.join(' '), x.symbols || '', x.use, x.kp || ''].join(' ').toLowerCase().replace(/\s+/g, '').includes(w.toLowerCase())).length;
      if (hit >= 1 && hit < allItems.length) return { w, hit };
    }
  }
  return null;
})();

async function pageChecks(b, mode, vp) {
  const ctx = await b.newContext({ viewport: vp, hasTouch: mode === 'mobile', deviceScaleFactor: mode === 'mobile' ? 2 : 1 });
  const page = await ctx.newPage(), errs = [];
  page.on('pageerror', e => errs.push('pageerror ' + e));
  page.on('console', m => { if (m.type() === 'error') errs.push('console ' + m.text()); });
  page.on('requestfailed', r => errs.push('requestfailed ' + r.url()));
  page.on('request', r => { if (!/^(file|data|about):/.test(r.url())) errs.push('外部連線 ' + r.url()); });
  const tag = `${mode}`;
  await page.goto(fileURL(HTML));
  await page.waitForFunction(() => window.FORMULA_SHEET);
  await page.evaluate(() => { try { localStorage.removeItem('physopt-formula-sheet'); } catch (e) { } });
  await page.reload(); await page.waitForFunction(() => window.FORMULA_SHEET);

  const L = await page.evaluate(() => {
    const vw = innerWidth;
    const secs = [...document.querySelectorAll('.sec')].map(s => ({ sec: s.dataset.sec, n: s.querySelectorAll('.card').length }));
    const boxes = [...document.querySelectorAll('.formula')].map(f => { const r = f.getBoundingClientRect(); return { id: f.closest('.card').id, l: r.left, r: r.right, txt: f.textContent.trim().length, sw: f.scrollWidth, cw: f.clientWidth }; });
    const cards = [...document.querySelectorAll('.card')].map(c => { const r = c.getBoundingClientRect(); return { id: c.id, r: r.right, l: r.left }; });
    const frs = [...document.querySelectorAll('.formula .fr')].map(f => { const k = [...f.children]; return k.length === 2 && k.every(x => x.tagName === 'SPAN' && x.textContent.trim()) && f.getBoundingClientRect().height > 0; });
    return { vw, sw: document.documentElement.scrollWidth, secs, boxes, cards, frs, nCard: document.querySelectorAll('.card').length,
      starB: document.querySelectorAll('.card .badge-star').length, skipB: document.querySelectorAll('.card .badge-skip').length,
      first: (document.querySelector('.sec') || {}).dataset?.sec, cnt: document.getElementById('cnt').textContent,
      toc: [...document.querySelectorAll('.toc a')].map(a => ({ href: a.getAttribute('href'), exists: !!document.querySelector(a.getAttribute('href')) })) };
  });
  ok(`${tag} 沒有橫向捲動`, L.sw <= L.vw, { sw: L.sw, vw: L.vw });
  ok(`${tag} 卡片數＝JSON 條數（${EXP.total}）`, L.nCard === EXP.total, { got: L.nCard, want: EXP.total });
  ok(`${tag} 每節都在、順序與條數一致`, JSON.stringify(L.secs) === JSON.stringify(EXP.secs), { got: L.secs, want: EXP.secs });
  if (DATA.some(d => d.section === 'teacher')) ok(`${tag} 老師節在最前面`, L.first === 'teacher', L.first);
  const badBox = L.boxes.filter(x => x.r > L.vw + 0.5 || x.l < -0.5);
  ok(`${tag} 公式框都在視窗內（${L.boxes.length} 個）`, L.boxes.length === EXP.total && !badBox.length, badBox.slice(0, 5));
  ok(`${tag} 沒有空白公式框`, L.boxes.every(x => x.txt > 0), L.boxes.filter(x => !x.txt).map(x => x.id));
  const badCard = L.cards.filter(x => x.r > L.vw + 0.5 || x.l < -0.5);
  ok(`${tag} 卡片都在視窗內`, !badCard.length, badCard.slice(0, 5));
  ok(`${tag} 分數都有分子與分母（${L.frs.length} 個）`, L.frs.every(Boolean), L.frs.map((x, i) => x ? null : i).filter(x => x !== null));
  ok(`${tag} ★ 徽章數＝star>0 條數（${EXP.star}）`, L.starB === EXP.star, { got: L.starB, want: EXP.star });
  ok(`${tag} 「不用背」徽章數＝skip 條數（${EXP.skip}）`, L.skipB === EXP.skip, { got: L.skipB, want: EXP.skip });
  ok(`${tag} 條數顯示`, L.cnt.includes(`${EXP.total}／${EXP.total}`), L.cnt);
  ok(`${tag} 目錄 ${L.toc.length} 個錨點都存在、數量＝節數`, L.toc.length === EXP.secs.length && L.toc.every(t => t.exists), L.toc);
  const long = L.boxes.filter(x => x.sw > x.cw + 1);
  if (long.length) {
    const sc = await page.evaluate(id => { const f = document.querySelector('#' + CSS.escape(id) + ' .formula'); const s = getComputedStyle(f).overflowX; f.scrollLeft = 9999; return { s, left: f.scrollLeft }; }, long[0].id);
    ok(`${tag} 長公式在自己的框內橫向捲動（${long.length} 個）`, (sc.s === 'auto' || sc.s === 'scroll') && sc.left > 0, sc);
    await page.evaluate(() => document.querySelectorAll('.formula').forEach(f => f.scrollLeft = 0));
  }

  // 截圖（頂部）
  await page.screenshot({ path: path.join(SHOT, `${mode}-top.png`) });

  // 目錄：每個錨點點了會捲到該節、並高亮
  for (const t of L.toc) {
    await page.click(`.toc a[href="${t.href}"]`); await page.waitForTimeout(150);
    const r = await page.evaluate(h => { const s = document.querySelector(h), top = s.getBoundingClientRect().top, st = document.querySelector('.stick').offsetHeight, a = document.querySelector('.toc a.on'); return { top, st, on: a && a.getAttribute('href'), bottom: innerHeight + scrollY >= document.documentElement.scrollHeight - 2 }; }, t.href);
    ok(`${tag} 目錄 ${t.href} 點了捲到該節`, (r.top >= r.st - 2 && r.top <= r.st + 40) || (r.bottom && r.top < innerHeightOf(vp)), r);
    ok(`${tag} 目錄 ${t.href} 高亮`, r.on === t.href || r.bottom, r);
    const sec = t.href.replace('#sec-', '');
    if (mode === 'desktop') await page.screenshot({ path: path.join(SHOT, `desktop-${sec}.png`) });
    if (mode === 'mobile' && sec === 'u11') await page.screenshot({ path: path.join(SHOT, 'mobile-u11.png') });
  }
  await page.evaluate(() => scrollTo(0, 0));

  // 搜尋
  const vis = () => page.evaluate(() => [...document.querySelectorAll('.card')].filter(c => c.offsetParent !== null).length);
  if (KEYWORD) {
    await page.fill('#q', KEYWORD.w); await page.waitForTimeout(60);
    const n1 = await vis();
    ok(`${tag} 搜尋「${KEYWORD.w}」可見卡片減少（${n1}／${EXP.total}，預期 ${KEYWORD.hit}）`, n1 === KEYWORD.hit && n1 < EXP.total, { n1, want: KEYWORD.hit });
    const sw = await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
    ok(`${tag} 搜尋中沒有橫向捲動`, sw);
  } else ok(`${tag} 找得到搜尋測試用的關鍵字`, false);
  await page.fill('#q', ''); await page.waitForTimeout(60);
  ok(`${tag} 清空搜尋恢復全部`, await vis() === EXP.total);
  await page.fill('#q', 'zzqx找不到的字'); await page.waitForTimeout(60);
  const none = await page.evaluate(() => ({ n: [...document.querySelectorAll('.card')].filter(c => c.offsetParent !== null).length, msg: document.getElementById('none').offsetParent !== null }));
  ok(`${tag} 沒結果時顯示提示`, none.n === 0 && none.msg, none);
  await page.click('#clear'); await page.waitForTimeout(60);
  ok(`${tag} 「清除搜尋與篩選」恢復全部`, await vis() === EXP.total && await page.evaluate(() => document.getElementById('none').offsetParent === null));

  // 兩個切換鈕
  await page.click('#tStar'); await page.waitForTimeout(60);
  const ns = await vis();
  ok(`${tag} 「只看 ★」只剩老師點名的（${EXP.star}）`, ns === EXP.star && await page.getAttribute('#tStar', 'aria-pressed') === 'true', { ns });
  await page.click('#tStar'); await page.click('#tSkip'); await page.waitForTimeout(60);
  const nk = await vis();
  ok(`${tag} 「隱藏不用背」少掉 ${EXP.skip} 條`, nk === EXP.total - EXP.skip && await page.getAttribute('#tSkip', 'aria-pressed') === 'true', { nk });
  await page.reload(); await page.waitForFunction(() => window.FORMULA_SHEET);
  ok(`${tag} 切換設定存到 localStorage、重新整理後還在`, await page.getAttribute('#tSkip', 'aria-pressed') === 'true' && await vis() === EXP.total - EXP.skip);
  await page.click('#tSkip'); await page.waitForTimeout(60);
  ok(`${tag} 關掉切換恢復全部`, await vis() === EXP.total);
  // 鍵盤：/ 聚焦搜尋、Esc 清空
  await page.keyboard.press('/'); await page.keyboard.type('zzqx');
  const foc = await page.evaluate(() => document.activeElement && document.activeElement.id);
  await page.keyboard.press('Escape'); await page.waitForTimeout(60);
  ok(`${tag} 鍵盤：/ 聚焦搜尋、Esc 清空`, foc === 'q' && await page.inputValue('#q') === '' && await vis() === EXP.total, foc);

  await page.screenshot({ path: path.join(SHOT, `${mode}-full.png`), fullPage: true });

  // 列印（桌機做一次就好）
  let pdfInfo = null;
  if (mode === 'desktop') {
    await page.fill('#q', 'zzqx找不到的字'); await page.click('#tStar'); await page.waitForTimeout(60);
    await page.emulateMedia({ media: 'print' });
    const pr = await page.evaluate(() => ({
      hidden: ['.stick', '.tools', '#none', '.toc', '#back', '#print'].map(q => { const e = document.querySelector(q); return !e || e.offsetParent === null && getComputedStyle(e).position !== 'fixed'; }),
      allCards: [...document.querySelectorAll('.card')].every(c => getComputedStyle(c).display !== 'none' && c.getBoundingClientRect().height > 0),
      secs: [...document.querySelectorAll('.sec')].every(s => getComputedStyle(s).display !== 'none'),
      bg: getComputedStyle(document.body).backgroundColor, color: getComputedStyle(document.body).color,
      stars: [...document.querySelectorAll('.badge-star')].every(b => /★/.test(b.textContent)),
    }));
    ok('print 工具列／目錄／按鈕隱藏', pr.hidden.every(Boolean), pr.hidden);
    ok('print 過濾中的卡片也全部顯示', pr.allCards && pr.secs, pr);
    ok('print 白底黑字', /rgb\(255, 255, 255\)/.test(pr.bg) && /rgb\(0, 0, 0\)/.test(pr.color), pr);
    ok('print ★ 徽章用文字標示（不只靠顏色）', pr.stars);
    const pdfPath = path.join(SHOT, '公式總整理.pdf');
    try {
      const buf = await page.pdf({ path: pdfPath, format: 'A4', printBackground: true, preferCSSPageSize: true });
      const pages = (buf.toString('latin1').match(/\/Type\s*\/Page[^s]/g) || []).length;
      pdfInfo = { path: path.relative(ROOT, pdfPath), pages, bytes: buf.length };
      ok(`print 輸出 PDF（${pages} 頁）`, pages > 0, pdfInfo);
    } catch (e) { ok('print 輸出 PDF', false, String(e)); }
    await page.emulateMedia({ media: 'screen' });
    await page.click('#clear'); await page.waitForTimeout(60);
    // 列印預覽截圖：A4 寬度
    const pv = await ctx.newPage();
    await pv.setViewportSize({ width: 794, height: 1123 });
    await pv.goto(fileURL(HTML)); await pv.waitForFunction(() => window.FORMULA_SHEET);
    await pv.emulateMedia({ media: 'print' });
    await pv.screenshot({ path: path.join(SHOT, 'print-preview.png'), fullPage: true });
    await pv.close();
  }
  ok(`${tag} 沒有 console／頁面錯誤、沒有外部連線`, !errs.length, errs.slice(0, 5));
  await ctx.close();
  return pdfInfo;
}
function innerHeightOf(vp) { return vp.height; }

async function appChecks(b, mode, vp) {
  const ctx = await b.newContext({ viewport: vp, hasTouch: mode === 'mobile', deviceScaleFactor: mode === 'mobile' ? 2 : 1 });
  const page = await ctx.newPage(), errs = [];
  page.on('pageerror', e => errs.push('pageerror ' + e));
  page.on('console', m => { if (m.type() === 'error' && !/net::ERR_CONNECTION_REFUSED/.test(m.text())) errs.push('console ' + m.text()); });
  const tag = `app ${mode}`;
  await page.goto(fileURL(path.join(ROOT, 'index.html')));
  await page.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel'));
  const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
  try {
    await page.evaluate(() => VOL.set('muted', true));
    const info = await page.evaluate(({ id, lid }) => { const p = LEARN_UI.packs.find(x => x.id === id); if (!p) return null; const i = p.lessons.findIndex(l => l.id === lid); return { i, l1: p.lessons.findIndex(l => l.id === 'l1'), launch: i >= 0 ? p.lessons[i].launch : null }; }, { id: UNIT, lid: LESSON });
    ok(`${tag} ${UNIT} 有「${LESSON}」課`, info && info.i >= 0, info);
    if (!info || info.i < 0) return;
    ok(`${tag} 這一課排在 l1 之後、launch 路徑正確`, info.i === info.l1 + 1 && info.launch === LAUNCH, info);
    await page.evaluate(id => App.go('learn', { pack: id }), UNIT);
    const row = await page.evaluate(i => { const r = document.querySelectorAll('.lles')[i]; return r && { n: r.querySelector('.lles-n').textContent, t: r.querySelector('b').textContent, launchRow: r.classList.contains('lles-launch'), tag: (r.querySelector('.tag') || {}).textContent || '', btn: r.querySelector('[data-play]').dataset.play }; }, info.i);
    ok(`${tag} 課程列表：⚡、標籤不是「3D 動畫」`, row && row.launchRow && row.n === '⚡' && /公式總整理/.test(row.t) && row.tag && !/3D/.test(row.tag), row);
    await page.click(`[data-play="${info.i}"]`);
    const fr = await page.waitForSelector('.launch-ov iframe', { timeout: 5000 }).then(() => true, () => false);
    ok(`${tag} 點了開外框`, fr); if (!fr) return;
    let frame = null; const want = fileURL(path.join(ROOT, LAUNCH));
    for (let t = 0; t < 40 && !frame; t++) { frame = page.frames().find(f => f.parentFrame() === page.mainFrame() && f.url() === want) || null; if (!frame) await page.waitForTimeout(200); }
    const ready = frame ? await frame.waitForFunction(() => window.FORMULA_SHEET && document.querySelectorAll('.card').length > 0, null, { timeout: 10000 }).then(() => true, () => false) : false;
    ok(`${tag} 外框內載入公式總整理`, ready && await page.evaluate(src => document.querySelector('.launch-ov iframe').getAttribute('src') === src, LAUNCH));
    if (ready) {
      const n = await frame.evaluate(() => document.querySelectorAll('.card').length);
      ok(`${tag} 外框內卡片數＝${EXP.total}`, n === EXP.total, n);
      const sw = await frame.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
      ok(`${tag} 外框內沒有橫向捲動`, sw);
    }
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(SHOT, `app-${mode}.png`) });
    if (ready) await frame.click('#back');
    await page.waitForTimeout(300);
    const after = await page.evaluate(() => ({ ov: !!document.querySelector('.launch-ov'), list: !!document.querySelector('#lBack') }));
    ok(`${tag} 按「← 回到課程」關外框、回到課程列表`, !after.ov && after.list, after);
    ok(`${tag} 沒有頁面錯誤`, !errs.length, errs.slice(0, 4));
  } finally {
    await page.evaluate(bk => { localStorage.clear(); Object.entries(bk).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup).catch(() => { });
    await ctx.close();
  }
}

(async () => {
  fs.mkdirSync(SHOT, { recursive: true }); fs.mkdirSync(path.dirname(RESULT), { recursive: true });
  ok('網頁存在', fs.existsSync(HTML), HTML);
  ok('讀得到 JSON 片段', DATA.length > 0, SRC);
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true });
  let pdf = null;
  try {
    for (const [mode, vp] of [['desktop', { width: 1280, height: 900 }], ['mobile', { width: 390, height: 844 }]]) {
      try { const r = await pageChecks(b, mode, vp); if (r) pdf = r; } catch (e) { ok(`${mode} 測試流程例外`, false, String(e && e.stack || e).slice(0, 600)); }
      if (!NOAPP) try { await appChecks(b, mode, vp); } catch (e) { ok(`app ${mode} 測試流程例外`, false, String(e && e.stack || e).slice(0, 600)); }
    }
  } finally { await b.close(); }
  const out = { date: new Date().toISOString(), src: path.relative(ROOT, SRC), html: path.relative(ROOT, HTML), expect: EXP, keyword: KEYWORD, pdf, app: !NOAPP, pass, fail, failed: checks.filter(c => !c.ok), checks };
  fs.writeFileSync(RESULT, JSON.stringify(out, null, 1));
  console.log(JSON.stringify({ pass, fail, pdf, expect: EXP }, null, 1));
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
