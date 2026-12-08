// 國考考點總整理單一頁面（lab/physopt/exam-points.html）與 physopt-final 的 launch 課檢查。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/final-exam-qa/points-check.cjs
// 環境變數：POINTS_SHOT 截圖資料夾（預設 output/國考考點總整理）、POINTS_RESULT 結果檔（預設 docs/期末考點總整理/points-qa.json）
// 檢查（file://，1280×900 與 390×844，獨立 context）：
//   - 頁面：無 console／頁面錯誤、不連外、無橫向捲動、考點數＝JSON、次數＝清單、口訣、目錄錨點、每題在 App 題庫找得到；
//     代表例題與題號視窗用 App 題目元件（qv-checks.cjs）：題幹／選項＝題庫、作答前不露答案、作答寫進作答紀錄、收藏寫進 App 收藏存檔、字型；
//   - App：physopt-final 有「points」課且在 formula 之後；點了開外框、載入、按「← 回到課程」關外框（App 的 localStorage 先備份後還原）。
const { chromium } = require('playwright');
const { pageQV } = require('./qv-checks.cjs');
const path = require('path'), fs = require('fs'), url = require('url');
const ROOT = path.resolve(__dirname, '..', '..');
const HTML = path.join(ROOT, 'lab/physopt/exam-points.html');
const CFG = JSON.parse(fs.readFileSync(path.join(__dirname, 'exam-points.json'), 'utf8'));
const SHOT = path.resolve(ROOT, process.env.POINTS_SHOT || 'output/國考考點總整理');
const RESULT = path.resolve(ROOT, process.env.POINTS_RESULT || 'docs/期末考點總整理/points-qa.json');
const UNIT = 'physopt-final', LESSON = 'points', LAUNCH = 'lab/physopt/exam-points.html';
const fileURL = p => url.pathToFileURL(p).href;
const checks = []; let pass = 0, fail = 0;
const ok = (name, cond, info) => { checks.push({ name, ok: !!cond, info: cond ? undefined : info }); cond ? pass++ : (fail++, console.log('FAIL', name, info === undefined ? '' : (typeof info === 'string' ? info : JSON.stringify(info)).slice(0, 400))); };

// 題庫原文（例題）
const BANK = {};
(function walk(d) { for (const f of fs.readdirSync(d)) { const p = path.join(d, f); if (fs.statSync(p).isDirectory()) walk(p); else if (f.endsWith('.json')) { const j = JSON.parse(fs.readFileSync(p, 'utf8')); for (const q of j.questions || []) BANK[j.set.id + '-' + q.n] = q; } } })(path.join(ROOT, 'content/bank/physopt'));
const plain = s => String(s).replace(/\*\*/g, '').replace(/`/g, '').replace(/\|/g, '').replace(/:?-{3,}:?/g, '').replace(/\s+/g, '');
const stemText = q => (Array.isArray(q.stem) ? q.stem.join('\n') : q.stem).replace(/^【[^】]*】\s*/, '');
// 清單 md 的次數
const LIST = fs.readFileSync(path.join(ROOT, 'docs/期末考點總整理/國考考點清單.md'), 'utf8');
const MISC = fs.readFileSync(path.join(__dirname, 'exam-points-misc.txt'), 'utf8').split('\n').filter(l => l.trim() && !l.startsWith('#'));

async function pageChecks(b, mode, vp) {
  const ctx = await b.newContext({ viewport: vp, hasTouch: mode === 'mobile', deviceScaleFactor: mode === 'mobile' ? 2 : 1 });
  const page = await ctx.newPage(), errs = [];
  page.on('pageerror', e => errs.push('pageerror ' + e));
  page.on('console', m => { if (m.type() === 'error') errs.push('console ' + m.text()); });
  page.on('request', r => { if (!/^(file|data|about):/.test(r.url())) errs.push('外部連線 ' + r.url()); });
  const tag = mode;
  await page.goto(fileURL(HTML));
  await page.waitForFunction(() => window.EXAM_POINTS);
  const info = await page.evaluate(() => ({
    app: window.EXAM_POINTS.app,
    n: document.querySelectorAll('.tp').length,
    sw: document.documentElement.scrollWidth, iw: innerWidth,
    order: [...document.querySelectorAll('.tp')].map(t => +t.dataset.n),
    tops: [...document.querySelectorAll('.tp')].map(t => ({ id: t.id.slice(2), n: +t.dataset.n, cnt: +t.querySelector('.cnt b').textContent, rule: (t.querySelector('.rule') || {}).innerText || '', others: [...t.querySelectorAll('.others .qb')].map(b => b.dataset.q), qid: (t.querySelector('.qv') || {}).dataset?.q })),
    misc: [...document.querySelectorAll('.misc li')].map(li => li.querySelector('.qb') && li.querySelector('.qb').dataset.q),
    missingQ: [...document.querySelectorAll('.qb, .qv')].map(b => b.dataset.q).filter(id => !Store.Q[id]),
    nq: new Set([...document.querySelectorAll('.qb, .qv')].map(b => b.dataset.q)).size,
    toc: [...document.querySelectorAll('.toc a')].map(a => a.getAttribute('href')).filter(h => !document.querySelector(h)),
  }));
  ok(`${tag} App 題庫與題目元件載入`, info.app, info.app);
  ok(`${tag} 考點數＝${CFG.topics.length}`, info.n === CFG.topics.length, info.n);
  ok(`${tag} 考點依出現次數由多到少排序`, info.order.every((v, i) => i === 0 || info.order[i - 1] >= v), info.order);
  ok(`${tag} 收起時沒有橫向捲動`, info.sw <= info.iw, [info.sw, info.iw]);
  ok(`${tag} 目錄錨點都存在`, !info.toc.length, info.toc);
  ok(`${tag} 頁面 ${info.nq} 題都在 App 題庫（Store.Q）找得到`, info.nq > 400 && !info.missingQ.length, info.missingQ.slice(0, 5));
  ok(`${tag} 零碎速記 ${MISC.length} 行、每行有看題目`, info.misc.length === MISC.length && info.misc.every(Boolean), info.misc.length);
  for (const t of info.tops) {
    const cfg = CFG.topics.find(x => x.id === t.id);
    ok(`${tag} ${t.id} 次數＝清單、其他題號數＝次數−1`, t.n === t.cnt && t.others.length === t.n - 1 && LIST.includes(` ${cfg.title}（${t.n} 題`), [t.n, t.cnt, t.others.length]);
    ok(`${tag} ${t.id} 有口訣`, t.rule.includes('判斷口訣') && t.rule.length > 30, t.rule.slice(0, 40));
    ok(`${tag} ${t.id} 例題＝${cfg.example}`, t.qid === cfg.example && !!BANK[cfg.example], t.qid);
  }
  await page.screenshot({ path: path.join(SHOT, `${mode}-collapsed.png`) });
  await pageQV(page, ok, tag, BANK, { shot: SHOT, mode, qbSel: '#t-u9-demand .others .qb' });
  const wide = await page.evaluate(() => [...document.querySelectorAll('main *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).map(e => e.tagName + '.' + e.className).slice(0, 5));
  ok(`${tag} 沒有元素超出視窗右緣`, !wide.length, wide);
  await page.evaluate(() => document.querySelector('#t-u11-tilt').scrollIntoView({ block: 'start' }));
  await page.waitForTimeout(150);
  await page.screenshot({ path: path.join(SHOT, `${mode}-formula.png`) });
  await page.click('.misc .qb'); await page.waitForSelector('#modalRoot .modal-bg');
  ok(`${tag} 零碎速記「看題目」開題目練習視窗`, await page.evaluate(() => /題目練習/.test(document.querySelector('#modalRoot .modal-bg h2').textContent)));
  await page.keyboard.press('Escape');
  ok(`${tag} 沒有頁面錯誤、不連外`, !errs.length, errs.slice(0, 4));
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
    const info = await page.evaluate(({ id, lid }) => { const p = LEARN_UI.packs.find(x => x.id === id); if (!p) return null; const i = p.lessons.findIndex(l => l.id === lid); return { i, f: p.lessons.findIndex(l => l.id === 'formula'), launch: i >= 0 ? p.lessons[i].launch : null, tag: i >= 0 ? p.lessons[i].launchTag : null }; }, { id: UNIT, lid: LESSON });
    ok(`${tag} ${UNIT} 有「${LESSON}」課、排在公式總整理之後`, info && info.i === info.f + 1 && info.launch === LAUNCH, info);
    if (!info || info.i < 0) return;
    await page.evaluate(id => App.go('learn', { pack: id }), UNIT);
    const row = await page.evaluate(i => { const r = document.querySelectorAll('.lles')[i]; return r && { n: r.querySelector('.lles-n').textContent, t: r.querySelector('b').textContent, launchRow: r.classList.contains('lles-launch'), tag: (r.querySelector('.tag') || {}).textContent || '' }; }, info.i);
    ok(`${tag} 課程列表：⚡、標題、標籤「單頁整理」`, row && row.launchRow && /國考考點總整理/.test(row.t) && row.tag === '單頁整理', row);
    await page.screenshot({ path: path.join(SHOT, `app-list-${mode}.png`) });
    await page.click(`[data-play="${info.i}"]`);
    const fr = await page.waitForSelector('.launch-ov iframe', { timeout: 5000 }).then(() => true, () => false);
    ok(`${tag} 點了開外框`, fr); if (!fr) return;
    let frame = null; const want = fileURL(path.join(ROOT, LAUNCH));
    for (let t = 0; t < 40 && !frame; t++) { frame = page.frames().find(f => f.parentFrame() === page.mainFrame() && f.url() === want) || null; if (!frame) await page.waitForTimeout(200); }
    const ready = frame ? await frame.waitForFunction(() => window.EXAM_POINTS && document.querySelectorAll('.tp').length > 0, null, { timeout: 10000 }).then(() => true, () => false) : false;
    ok(`${tag} 外框內載入考點總整理`, ready);
    if (ready) {
      const r = await frame.evaluate(() => ({ n: document.querySelectorAll('.tp').length, sw: document.documentElement.scrollWidth <= innerWidth }));
      ok(`${tag} 外框內考點數＝${CFG.topics.length}、沒有橫向捲動`, r.n === CFG.topics.length && r.sw, r);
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
