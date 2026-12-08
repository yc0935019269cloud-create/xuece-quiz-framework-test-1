// 國考考點總整理單一頁面（lab/physopt/exam-points.html）與 physopt-final 的 launch 課檢查。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/final-exam-qa/points-check.cjs
// 環境變數：POINTS_SHOT 截圖資料夾（預設 output/國考考點總整理）、POINTS_RESULT 結果檔（預設 docs/期末考點總整理/points-qa.json）
// 檢查（file://，1280×900 與 390×844，獨立 context）：
//   - 頁面：無 console／頁面錯誤、不連外、無橫向捲動（收起、全部展開都量）、考點數＝JSON、每個考點有例題（題幹、4 選項）、
//     答案預設全部收起、點了展開後正確選項標綠且和題庫答案一致、題幹／選項／答案和題庫原文一致、次數＝清單、只看高頻切換、目錄錨點；
//   - App：physopt-final 有「points」課且在 formula 之後；點了開外框、載入、按「← 回到課程」關外框（App 的 localStorage 先備份後還原）。
const { chromium } = require('playwright');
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
    n: document.querySelectorAll('.tp').length,
    open: document.querySelectorAll('details.ans[open]').length,
    ans: document.querySelectorAll('details.ans').length,
    sw: document.documentElement.scrollWidth, iw: innerWidth,
    order: [...document.querySelectorAll('.tp')].map(t => +t.dataset.n),
    tops: [...document.querySelectorAll('.tp')].map(t => ({ id: t.id.slice(2), n: +t.dataset.n, cnt: +t.querySelector('.cnt b').textContent, rule: (t.querySelector('.rule') || {}).innerText || '', others: [...t.querySelectorAll('.others .qb')].map(b => b.dataset.q), ch: t.querySelectorAll('.ex .choices li').length, stem: (t.querySelector('.ex .stem') || {}).innerText || '', choices: [...t.querySelectorAll('.ex .choices .ct')].map(c => c.innerText), ans: (t.querySelector('.ans-k b') || {}).textContent, mark: [...t.querySelectorAll('.ex .choices li')].findIndex(li => li.hasAttribute('data-ans')), qid: ((t.querySelector('.qid') || {}).textContent || '').replace('題庫 ', '') })),
    misc: [...document.querySelectorAll('.misc li')].map(li => li.querySelector('.qb') && li.querySelector('.qb').dataset.q),
    btns: [...document.querySelectorAll('.qb')].map(b => b.dataset.q).filter(q => !window.EXAM_POINTS.data[q]),
    toc: [...document.querySelectorAll('.toc a')].map(a => a.getAttribute('href')).filter(h => !document.querySelector(h)),
    data: window.EXAM_POINTS.data,
  }));
  ok(`${tag} 考點數＝${CFG.topics.length}`, info.n === CFG.topics.length, info.n);
  ok(`${tag} 考點依出現次數由多到少排序`, info.order.every((v, i) => i === 0 || info.order[i - 1] >= v), info.order);
  ok(`${tag} 答案預設全部收起`, info.ans === CFG.topics.length && info.open === 0, [info.ans, info.open]);
  ok(`${tag} 收起時沒有橫向捲動`, info.sw <= info.iw, [info.sw, info.iw]);
  ok(`${tag} 目錄錨點都存在`, !info.toc.length, info.toc);
  ok(`${tag} 所有題號按鈕都有題目資料`, !info.btns.length, info.btns);
  ok(`${tag} 零碎速記 ${MISC.length} 行、每行有看題目`, info.misc.length === MISC.length && info.misc.every(Boolean), info.misc.length);
  // 懸浮視窗資料：全部和題庫原文一致
  const strip = h => String(h).replace(/<[^>]+>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&amp;/g, '&');
  const bad = Object.entries(info.data).filter(([id, d]) => { const q = BANK[id]; return !q || plain(strip(d.s)) !== plain(stemText(q)) || d.c.length !== q.choices.length || d.c.some((c, i) => plain(strip(c)) !== plain(q.choices[i])) || d.a !== q.answer; }).map(([id]) => id);
  ok(`${tag} 懸浮視窗 ${Object.keys(info.data).length} 題的題幹／選項／答案＝題庫原文`, Object.keys(info.data).length > 400 && !bad.length, bad.slice(0, 5));
  for (const t of info.tops) {
    const cfg = CFG.topics.find(x => x.id === t.id), q = BANK[cfg.example];
    ok(`${tag} ${t.id} 次數＝清單、其他題號數＝次數−1`, t.n === t.cnt && t.others.length === t.n - 1 && LIST.includes(` ${cfg.title}（${t.n} 題`), [t.n, t.cnt, t.others.length]);
    ok(`${tag} ${t.id} 有口訣`, t.rule.includes('判斷口訣') && t.rule.length > 30, t.rule.slice(0, 40));
    ok(`${tag} ${t.id} 例題＝${cfg.example}`, t.qid === cfg.example && !!q, t.qid);
    if (!q) continue;
    ok(`${tag} ${t.id} 題幹與題庫原文一致`, plain(t.stem) === plain(stemText(q)), [t.stem.slice(0, 80), stemText(q).slice(0, 80)]);
    ok(`${tag} ${t.id} 選項與題庫原文一致`, t.ch === q.choices.length && t.choices.every((c, i) => plain(c) === plain(q.choices[i])), t.choices);
    ok(`${tag} ${t.id} 答案＝題庫且標在正確選項`, t.ans === q.answer && t.mark === 'ABCD'.indexOf(q.answer), [t.ans, t.mark, q.answer]);
  }
  await page.screenshot({ path: path.join(SHOT, `${mode}-collapsed.png`) });
  await page.click('.tp details.ans > summary');
  await page.waitForTimeout(200);
  const one = await page.evaluate(() => ({ open: document.querySelectorAll('details.ans[open]').length, green: getComputedStyle(document.querySelector('.tp .ex.show li[data-ans] .opt')).backgroundColor }));
  ok(`${tag} 點一下只展開一題、正確選項變綠`, one.open === 1 && /123, 237, 159/.test(one.green), one);
  await page.evaluate(() => document.querySelector('.tp .ex').scrollIntoView({ block: 'start' }));
  await page.waitForTimeout(150);
  await page.screenshot({ path: path.join(SHOT, `${mode}-expanded.png`) });
  await page.click('#tAll');
  const allOpen = await page.evaluate(() => ({ open: document.querySelectorAll('details.ans[open]').length, sw: document.documentElement.scrollWidth, iw: innerWidth }));
  ok(`${tag} 全部展開後沒有橫向捲動`, allOpen.open === CFG.topics.length && allOpen.sw <= allOpen.iw, allOpen);
  const wide = await page.evaluate(() => [...document.querySelectorAll('main *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).map(e => e.tagName + '.' + e.className).slice(0, 5));
  ok(`${tag} 沒有元素超出視窗右緣`, !wide.length, wide);
  await page.evaluate(() => document.querySelector('#t-u11-tilt').scrollIntoView({ block: 'start' }));
  await page.waitForTimeout(150);
  await page.screenshot({ path: path.join(SHOT, `${mode}-formula.png`) });
  await page.click('#tAll');
  // 懸浮視窗：其他同考點題號
  const qbSel = '#t-u9-demand .others .qb';
  const qid1 = await page.getAttribute(qbSel, 'data-q');
  await page.click(qbSel);
  const m1 = await page.evaluate(() => { const m = document.querySelector('#mdl'), b = document.querySelector('#mdlB'), box = document.querySelector('.mdl-box').getBoundingClientRect(), x = document.querySelector('#mdlX').getBoundingClientRect(); return { vis: !m.hidden, stem: b.querySelector('.stem').innerText, ans: b.querySelector('.ans-k b').textContent, mark: [...b.querySelectorAll('.choices li')].findIndex(li => li.hasAttribute('data-ans')), lock: getComputedStyle(document.documentElement).overflow, fit: box.left >= 0 && box.right <= innerWidth && box.top >= 0 && box.bottom <= innerHeight, xbtn: x.width >= 40 && x.height >= 36 && x.top >= 0, bw: b.scrollWidth <= b.clientWidth }; });
  const q1 = BANK[qid1];
  ok(`${tag} 點題號開懸浮視窗：題幹、答案＝題庫`, m1.vis && plain(m1.stem) === plain(stemText(q1)) && m1.ans === q1.answer && m1.mark === 'ABCD'.indexOf(q1.answer), m1);
  ok(`${tag} 懸浮視窗在畫面內、關閉鈕夠大、背景鎖捲動、內容不橫向超出`, m1.fit && m1.xbtn && m1.lock === 'hidden' && m1.bw, m1);
  await page.click('#mdlX');
  ok(`${tag} 按 ✕ 關閉`, await page.evaluate(() => document.querySelector('#mdl').hidden));
  // 零碎速記的看題目＋點背景關閉；挑一題詳解長的看內捲動
  const longId = await page.evaluate(() => { let best = null, len = 0; document.querySelectorAll('.misc .qb').forEach(b => { const d = window.EXAM_POINTS.data[b.dataset.q]; const L = d.s.length + d.e.length; if (L > len) { len = L; best = b.dataset.q; } }); return best; });
  await page.click(`.misc .qb[data-q="${longId}"]`);
  const m2 = await page.evaluate(() => { const b = document.querySelector('#mdlB'); const y0 = scrollY; b.scrollTop = 200; return { vis: !document.querySelector('#mdl').hidden, inner: b.scrollHeight > b.clientHeight ? b.scrollTop > 0 : 'short', pageStill: scrollY === y0 }; });
  ok(`${tag} 零碎速記「看題目」開視窗、長內容在視窗內捲動`, m2.vis && m2.inner !== false && m2.pageStill, m2);
  if (mode === 'mobile') { await page.evaluate(() => { document.querySelector('#mdlB').scrollTop = 0; }); await page.waitForTimeout(100); await page.screenshot({ path: path.join(SHOT, 'mobile-modal.png') }); }
  await page.mouse.click(3, 3);
  ok(`${tag} 點背景關閉`, await page.evaluate(() => document.querySelector('#mdl').hidden && getComputedStyle(document.documentElement).overflow !== 'hidden'));
  await page.click(qbSel); await page.keyboard.press('Escape');
  ok(`${tag} Esc 關閉`, await page.evaluate(() => document.querySelector('#mdl').hidden));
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
