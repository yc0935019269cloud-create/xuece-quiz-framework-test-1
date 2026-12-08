// 老師課堂題考點總整理單一頁面（lab/physopt/class-points.html）與 physopt-final 的 launch 課檢查。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/final-exam-qa/class-check.cjs
// 環境變數：CLASS_SHOT 截圖資料夾（預設 output/老師課堂題考點總整理）、CLASS_RESULT 結果檔（預設 docs/期末考點總整理/class-qa.json）
// 檢查（file://，1280×900 與 390×844，獨立 context，localStorage 一開始是空的、App 測試先備份後還原）：
//   - 題庫「老師課堂題（講義原題）」每一題都剛好出現一次（例題、同考點題號、速記表），沒有漏、沒有多；每題在 App 題庫（Store.Q）找得到；
//   - 考點數、分區、各區內依次數排序、次數、口訣、目錄錨點、無橫向捲動；
//   - 代表例題與題號視窗用 App 題目元件（qv-checks.cjs）：作答前不露答案、作答寫進作答紀錄、收藏寫進 App 收藏存檔、字型；
//   - App：class 課在 points 之後；外框開啟／關閉；獨立頁收藏的題在 App 收藏清單看得到；外框內收藏 App 不重整就同步，且 App 再收藏不會蓋掉。
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), url = require('url');
const { pageQV, appFav } = require('./qv-checks.cjs');
const ROOT = path.resolve(__dirname, '..', '..');
const HTML = path.join(ROOT, 'lab/physopt/class-points.html');
const CFG = JSON.parse(fs.readFileSync(path.join(__dirname, 'class-points.json'), 'utf8'));
const SHOT = path.resolve(ROOT, process.env.CLASS_SHOT || 'output/老師課堂題考點總整理');
const RESULT = path.resolve(ROOT, process.env.CLASS_RESULT || 'docs/期末考點總整理/class-qa.json');
const UNIT = 'physopt-final', LESSON = 'class', AFTER = 'points', LAUNCH = 'lab/physopt/class-points.html';
const fileURL = p => url.pathToFileURL(p).href;
const checks = []; let pass = 0, fail = 0;
const ok = (name, cond, info) => { checks.push({ name, ok: !!cond, info: cond ? undefined : info }); cond ? pass++ : (fail++, console.log('FAIL', name, info === undefined ? '' : (typeof info === 'string' ? info : JSON.stringify(info)).slice(0, 400))); };

const BANK = {}, CLASS = new Set();
(function walk(d) { for (const f of fs.readdirSync(d)) { const p = path.join(d, f); if (fs.statSync(p).isDirectory()) walk(p); else if (f.endsWith('.json')) { const j = JSON.parse(fs.readFileSync(p, 'utf8')); for (const q of j.questions || []) { const id = j.set.id + '-' + q.n; BANK[id] = q; if ((j.set.path || [])[1] === '老師課堂題（講義原題）') CLASS.add(id); } } } })(path.join(ROOT, 'content/bank/physopt'));
const MISC = fs.readFileSync(path.join(__dirname, 'class-points-misc.txt'), 'utf8').split('\n').filter(l => l.trim() && !l.startsWith('#'));
let favFromPage = [];

async function pageChecks(b, mode, vp) {
  const ctx = await b.newContext({ viewport: vp, hasTouch: mode === 'mobile', deviceScaleFactor: mode === 'mobile' ? 2 : 1 });
  const page = await ctx.newPage(), errs = [];
  page.on('pageerror', e => errs.push('pageerror ' + e));
  page.on('console', m => { if (m.type() === 'error') errs.push('console ' + m.text()); });
  page.on('request', r => { if (!/^(file|data|about):/.test(r.url())) errs.push('外部連線 ' + r.url()); });
  const tag = mode;
  await page.goto(fileURL(HTML));
  await page.waitForFunction(() => window.CLASS_POINTS);
  const info = await page.evaluate(() => ({
    app: window.CLASS_POINTS.app,
    n: document.querySelectorAll('.tp').length,
    sw: document.documentElement.scrollWidth, iw: innerWidth,
    secs: [...document.querySelectorAll('section.sec')].map(s => ({ id: s.id, order: [...s.querySelectorAll('.tp')].map(t => +t.dataset.n) })),
    tops: [...document.querySelectorAll('.tp')].map(t => ({ id: t.id.slice(2), n: +t.dataset.n, cnt: +t.querySelector('.cnt b').textContent, rule: (t.querySelector('.rule') || {}).innerText || '', others: [...t.querySelectorAll('.others .qb')].map(b => b.dataset.q), qid: (t.querySelector('.qv') || {}).dataset?.q })),
    misc: [...document.querySelectorAll('.misc li')].map(li => li.querySelector('.qb') && li.querySelector('.qb').dataset.q),
    allIds: [...document.querySelectorAll('.qb, .qv')].map(b => b.dataset.q),
    missingQ: [...document.querySelectorAll('.qb, .qv')].map(b => b.dataset.q).filter(id => !Store.Q[id]),
    toc: [...document.querySelectorAll('.toc a')].map(a => a.getAttribute('href')).filter(h => !document.querySelector(h)),
  }));
  ok(`${tag} App 題庫與題目元件載入`, info.app, info.app);
  ok(`${tag} 考點數＝${CFG.topics.length}`, info.n === CFG.topics.length, info.n);
  ok(`${tag} 幾何光學與單元六～十二分區（${CFG.sections.length} 區＋速記）`, CFG.sections.every(s => info.secs.some(x => x.id === 's-' + s.id)) && info.secs.some(x => x.id === 'b-misc'), info.secs.map(s => s.id));
  ok(`${tag} 各區內考點依出現次數由多到少`, info.secs.every(s => s.order.every((v, i) => i === 0 || s.order[i - 1] >= v)), info.secs);
  ok(`${tag} 收起時沒有橫向捲動`, info.sw <= info.iw, [info.sw, info.iw]);
  ok(`${tag} 目錄錨點都存在`, !info.toc.length, info.toc);
  ok(`${tag} 所有題目在 App 題庫（Store.Q）找得到`, !info.missingQ.length, info.missingQ.slice(0, 5));
  ok(`${tag} 零碎速記 ${MISC.length} 行、每行有看題目`, info.misc.length === MISC.length && info.misc.every(Boolean), info.misc.length);
  const seen = {};
  for (const t of info.tops) for (const q of [t.qid, ...t.others]) seen[q] = (seen[q] || 0) + 1;
  for (const q of info.misc) seen[q] = (seen[q] || 0) + 1;
  const missing = [...CLASS].filter(q => !seen[q]), dup = Object.keys(seen).filter(q => seen[q] > 1), extra = Object.keys(seen).filter(q => !CLASS.has(q));
  ok(`${tag} 老師課堂題 ${CLASS.size} 題每題都出現（無漏）`, CLASS.size >= 190 && !missing.length, missing);
  ok(`${tag} 每題只出現一次、沒有範圍外的題`, !dup.length && !extra.length, { dup, extra });
  for (const t of info.tops) {
    const cfg = CFG.topics.find(x => x.id === t.id);
    ok(`${tag} ${t.id} 次數＝題數、其他題號數＝次數−1、例題＝${cfg.example}`, t.n === cfg.qids.length && t.cnt === t.n && t.others.length === t.n - 1 && t.qid === cfg.example, [t.n, t.cnt, t.others.length, t.qid]);
    ok(`${tag} ${t.id} 有口訣`, t.rule.includes('判斷口訣') && t.rule.length > 30, t.rule.slice(0, 40));
  }
  await page.screenshot({ path: path.join(SHOT, `${mode}-collapsed.png`) });
  const r = await pageQV(page, ok, tag, BANK, { shot: SHOT, mode, qbSel: '#t-g-main .others .qb' });
  favFromPage = [r.favId, r.modalFav];
  const wide = await page.evaluate(() => [...document.querySelectorAll('main *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).map(e => e.tagName + '.' + e.className).slice(0, 5));
  ok(`${tag} 作答後沒有元素超出視窗右緣`, !wide.length, wide);
  await page.click(`.misc .qb`); await page.waitForSelector('#modalRoot .modal-bg');
  ok(`${tag} 零碎速記「看題目」開題目練習視窗`, await page.evaluate(() => /題目練習/.test(document.querySelector('#modalRoot .modal-bg h2').textContent)));
  await page.keyboard.press('Escape');
  if (mode === 'mobile') { await page.evaluate(() => document.querySelector('#b-misc').scrollIntoView({ block: 'start' })); await page.waitForTimeout(150); await page.screenshot({ path: path.join(SHOT, 'mobile-misc.png') }); }
  ok(`${tag} 沒有頁面錯誤、不連外`, !errs.length, errs.slice(0, 4));
  // 獨立開啟的頁面收藏後，同一個瀏覽器開 App：收藏清單看得到
  const app = await ctx.newPage();
  await app.goto(fileURL(path.join(ROOT, 'index.html')));
  await app.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel'));
  await app.evaluate(() => VOL.set('muted', true));
  await appFav(app, ok, `${tag} 獨立頁→App`, favFromPage, SHOT, mode);
  await ctx.close();
}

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
    const info = await page.evaluate(({ id, lid, after }) => { const p = LEARN_UI.packs.find(x => x.id === id); if (!p) return null; const i = p.lessons.findIndex(l => l.id === lid); return { i, f: p.lessons.findIndex(l => l.id === after), launch: i >= 0 ? p.lessons[i].launch : null }; }, { id: UNIT, lid: LESSON, after: AFTER });
    ok(`${tag} ${UNIT} 有「${LESSON}」課、排在國考考點總整理之後`, info && info.i === info.f + 1 && info.launch === LAUNCH, info);
    if (!info || info.i < 0) return;
    await page.evaluate(id => App.go('learn', { pack: id }), UNIT);
    const row = await page.evaluate(i => { const r = document.querySelectorAll('.lles')[i]; return r && { t: r.querySelector('b').textContent, launchRow: r.classList.contains('lles-launch'), tag: (r.querySelector('.tag') || {}).textContent || '' }; }, info.i);
    ok(`${tag} 課程列表：⚡、標題、標籤「單頁整理」`, row && row.launchRow && /老師課堂題考點總整理/.test(row.t) && row.tag === '單頁整理', row);
    await page.screenshot({ path: path.join(SHOT, `app-list-${mode}.png`) });
    await page.click(`[data-play="${info.i}"]`);
    const fr = await page.waitForSelector('.launch-ov iframe', { timeout: 5000 }).then(() => true, () => false);
    ok(`${tag} 點了開外框`, fr); if (!fr) return;
    let frame = null; const want = fileURL(path.join(ROOT, LAUNCH));
    for (let t = 0; t < 40 && !frame; t++) { frame = page.frames().find(f => f.parentFrame() === page.mainFrame() && f.url() === want) || null; if (!frame) await page.waitForTimeout(200); }
    const ready = frame ? await frame.waitForFunction(() => window.CLASS_POINTS && window.CLASS_POINTS.app && document.querySelectorAll('.qv .qbox').length > 0, null, { timeout: 15000 }).then(() => true, () => false) : false;
    ok(`${tag} 外框內載入考點總整理與 App 題目元件`, ready);
    let fid = null;
    if (ready) {
      const r = await frame.evaluate(() => ({ n: document.querySelectorAll('.tp').length, sw: document.documentElement.scrollWidth <= innerWidth }));
      ok(`${tag} 外框內考點數＝${CFG.topics.length}、沒有橫向捲動`, r.n === CFG.topics.length && r.sw, r);
      // 外框內收藏一題：App（外層）不用重整就讀到；App 接著再收藏別題，兩題都在（不會互相蓋掉）
      fid = await frame.evaluate(() => document.querySelectorAll('.qv[data-q]')[1].dataset.q);
      await frame.click(`.qv[data-q="${fid}"] [data-fav-toggle]`);
      await page.waitForTimeout(300);
      const s1 = await page.evaluate(id => ({ fav: Store.isFavorite(id), exp: !!JSON.parse(Store.exportAll()).favorites.items[id] }), fid);
      ok(`${tag} 外框內收藏 → App 不重整就同步（Store 與雲端同步用的 exportAll）`, s1.fav && s1.exp, s1);
      const other = 'physopt-teacher-u1-2';
      await page.evaluate(id => Store.setFavorite(id, true), other);
      const s2 = await page.evaluate(ids => { const k = Object.keys(localStorage).find(k => /^qg_.+_favorites$/.test(k)); const f = JSON.parse(localStorage.getItem(k)); return ids.map(id => !!f.items[id]); }, [fid, other]);
      ok(`${tag} App 之後再收藏別題，外框收藏的題沒有被蓋掉`, s2.every(Boolean), s2);
      await page.evaluate(id => Store.setFavorite(id, false), other);
      await frame.evaluate(() => document.querySelector('.qv[data-q]').closest('.tp').scrollIntoView({ block: 'start' }));
    }
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(SHOT, `app-${mode}.png`) });
    if (ready) await frame.click('#back');
    await page.waitForTimeout(300);
    const after = await page.evaluate(() => ({ ov: !!document.querySelector('.launch-ov'), list: !!document.querySelector('#lBack') }));
    ok(`${tag} 按「← 回到課程」關外框、回到課程列表`, !after.ov && after.list, after);
    if (fid) await appFav(page, ok, `${tag} 外框→App`, [fid], SHOT, mode + '-frame');
    ok(`${tag} 沒有頁面錯誤`, !errs.length, errs.slice(0, 4));
  } finally {
    await page.evaluate(bk => { localStorage.clear(); Object.entries(bk).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup).catch(() => { });
    await ctx.close();
  }
}

(async () => {
  fs.mkdirSync(SHOT, { recursive: true }); fs.mkdirSync(path.dirname(RESULT), { recursive: true });
  ok('網頁存在', fs.existsSync(HTML), HTML);
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true });
  try {
    for (const [mode, vp] of [['desktop', { width: 1280, height: 900 }], ['mobile', { width: 390, height: 844 }]]) {
      try { await pageChecks(b, mode, vp); } catch (e) { ok(`${mode} 測試流程例外`, false, String(e && e.stack || e).slice(0, 600)); }
      try { await appChecks(b, mode, vp); } catch (e) { ok(`app ${mode} 測試流程例外`, false, String(e && e.stack || e).slice(0, 600)); }
    }
  } finally { await b.close(); }
  fs.writeFileSync(RESULT, JSON.stringify({ date: new Date().toISOString(), pass, fail, failed: checks.filter(c => !c.ok), checks }, null, 1));
  console.log(JSON.stringify({ pass, fail }));
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
