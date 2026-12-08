// 國考考點總整理（points）、老師課堂題考點總整理（class）改成學習模式原生課程後的檢查（v229）。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/final-exam-qa/native-check.cjs
// 環境變數：NATIVE_SHOT 截圖資料夾（預設 .workers/evidence/physopt-native）、NATIVE_RESULT 結果檔（預設 docs/期末考點總整理/native-qa.json）
// 檢查（file://，1280×900 與 390×844，獨立 context，localStorage 先備份後還原）：
//   - 兩課都是一般課程（沒有 launch）、在 App 播放器裡開：頂部工具列、課程標題列、離開／完成按鈕都在，沒有外框 iframe、沒有戰鬥條；
//   - 內容與獨立頁相同：考點 id 與順序、判斷口訣、題號、零碎速記、代表例題一樣；作答前不露答案；作答寫作答紀錄；收藏寫 App 收藏；
//     題號開 App 題目練習視窗（標楷體）、Esc 只關視窗不離開課程；目錄在頁內捲動、不改網址；在答案按鈕上按 Space／Enter 不會跳到完成；
//   - 標楷體只在這兩課的內容：課程標題列與其他課的正文字型不變；390px 沒有橫向捲動；
//   - AI 助教：LEARN_UI.pageCtx() 附目前捲到的考點文字；練習視窗開著時附那一題（qid）；AI 視窗顯示「本頁」；
//   - 在課內打開 ☰ 多功能：⚙ 設定、🧮 計算機、📝 計算紙、💬 AI 助教都能開（截圖）；
//   - 舊存檔（launch 時代已看過 points／class、其他課有進度、有收藏）載入：課程列表與進度、收藏照舊，課程能開能完成；
//     launch 時代只打開過的兩課（done:1、沒有 last）當作未完成，第一次按「完成本課」拿首次完成獎勵；正式完成過（有 last）與其他課不受影響（v230）。
//   - 桌機鍵盤（v230）：焦點在頁面本身（點正文後）按 Space／Enter 不會完成本課、Space 照常往下捲；焦點在「完成本課」按鈕上按 Enter 才完成。
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), url = require('url');
const ROOT = path.resolve(__dirname, '..', '..');
const SHOT = path.resolve(ROOT, process.env.NATIVE_SHOT || '.workers/evidence/physopt-native');
const RESULT = path.resolve(ROOT, process.env.NATIVE_RESULT || 'docs/期末考點總整理/native-qa.json');
const UNIT = 'physopt-final';
const LESSONS = [{ id: 'points', page: 'lab/physopt/exam-points.html', name: '國考考點總整理' }, { id: 'class', page: 'lab/physopt/class-points.html', name: '老師課堂題考點總整理' }];
const FONT0 = 'DFKai-SB';
const fileURL = p => url.pathToFileURL(p).href;
const checks = []; let pass = 0, fail = 0;
const ok = (name, cond, info) => { checks.push({ name, ok: !!cond, info: cond ? undefined : info }); cond ? pass++ : (fail++, console.log('FAIL', name, info === undefined ? '' : (typeof info === 'string' ? info : JSON.stringify(info)).slice(0, 400))); };

// 頁面內容摘要（獨立頁的 main 與 App 課程內 .psheet 用同一套）
const SUMMARY = root => {
  const R = document.querySelector(root);
  return {
    tp: [...R.querySelectorAll('.tp')].map(t => t.id),
    rules: [...R.querySelectorAll('.tp .rule')].map(r => r.innerText.replace(/\s+/g, '')),
    qb: [...R.querySelectorAll('.qb')].map(b => b.dataset.q),
    qv: [...R.querySelectorAll('.qv[data-q]')].map(b => b.dataset.q),
    misc: R.querySelectorAll('.misc li').length,
    toc: [...document.querySelectorAll('.toc a')].map(a => a.getAttribute('href')),
    shown: [...R.querySelectorAll('.qv[data-q]')].filter(s => s.querySelector('.explain, .verdict, .opt.correct')).map(s => s.dataset.q),
  };
};

async function newPage(b, vp, mode) {
  const ctx = await b.newContext({ viewport: vp, hasTouch: mode === 'mobile', deviceScaleFactor: mode === 'mobile' ? 2 : 1 });
  const page = await ctx.newPage(), errs = [];
  page.on('pageerror', e => errs.push('pageerror ' + e));
  page.on('console', m => { if (m.type() === 'error' && !/net::ERR_|Failed to load resource/.test(m.text())) errs.push('console ' + m.text()); });
  return { ctx, page, errs };
}
async function openApp(page) {
  await page.goto(fileURL(path.join(ROOT, 'index.html')));
  await page.waitForFunction(id => typeof App !== 'undefined' && document.querySelector('#screen .panel') && LEARN_UI.packs && LEARN_UI.packs.some(x => x.id === id), UNIT);
}
async function closeMenus(page) {
  await page.evaluate(() => { document.querySelectorAll('#calcPanel, #padPanel, #volPop').forEach(p => { const x = p.querySelector('.close, [data-close], .calc-x, .pad-x'); if (!p.hidden && x) x.click(); p.hidden = true; }); const ai = document.getElementById('aiPanel'); if (ai && !ai.hidden && typeof AI !== 'undefined') AI.toggle(false); const m = document.getElementById('toolMenu'); if (m) m.hidden = true; });
}

async function lessonChecks(b, mode, vp, L, ref) {
  const { ctx, page, errs } = await newPage(b, vp, mode);
  const tag = `${mode} ${L.id}`;
  await openApp(page);
  const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
  try {
    await page.evaluate(() => VOL.set('muted', true));
    // 其他課的正文字型（開這課之前）
    const l1Font = await page.evaluate(id => { const p = LEARN_UI.packs.find(x => x.id === id); App.go('learn', { pack: id }); return p.lessons.findIndex(l => l.id === 'l1'); }, UNIT);
    await page.click(`[data-play="${l1Font}"]`); await page.waitForSelector('#lpBody');
    const fontBefore = await page.evaluate(() => getComputedStyle(document.querySelector('#lpBody h3, #lpBody p')).fontFamily);
    await page.click('#lpExit');

    const info = await page.evaluate(({ id, lid }) => { const p = LEARN_UI.packs.find(x => x.id === id), i = p.lessons.findIndex(l => l.id === lid), l = p.lessons[i]; return { i, launch: l.launch || null, steps: l.steps.map(s => s.type), prev: p.lessons[i - 1] && p.lessons[i - 1].id }; }, { id: UNIT, lid: L.id });
    ok(`${tag} 是一般課程（沒有 launch、一步「考點整理」）、順序不變`, !info.launch && info.steps.join() === 'sheet' && info.prev === (L.id === 'points' ? 'formula' : 'points'), info);
    const row = await page.evaluate(i => { const r = document.querySelectorAll('.lles')[i]; return r && { t: r.querySelector('b').textContent, launchRow: r.classList.contains('lles-launch') }; }, info.i);
    ok(`${tag} 課程列表：一般課程列（不是外框頁）`, row && !row.launchRow && row.t.includes(L.name), row);
    await page.click(`[data-play="${info.i}"]`);
    await page.waitForSelector('#lpBody .psheet .tp');
    const shell = await page.evaluate(() => ({
      topbar: !!document.querySelector('#topbar') && getComputedStyle(document.querySelector('#topbar')).display !== 'none',
      tool: !!document.querySelector('#toolBtn'), head: !!document.querySelector('.lp-head #lpExit'), next: (document.querySelector('#lpNext') || {}).textContent || '',
      iframe: !!document.querySelector('.launch-ov, #lpBody iframe'), battle: getComputedStyle(document.querySelector('#lpBattlePin')).display === 'none' || !document.querySelector('#lbStage').innerHTML.trim(),
      battleBtn: document.querySelector('#lpBattle').hidden, sw: document.documentElement.scrollWidth, iw: innerWidth,
    }));
    ok(`${tag} 在 App 課程播放器裡：頂部工具列、☰、離開、完成本課都在；沒有外框`, shell.topbar && shell.tool && shell.head && /完成本課/.test(shell.next) && !shell.iframe, shell);
    ok(`${tag} 沒有戰鬥條（只有考點整理的課）`, shell.battle && shell.battleBtn, shell);
    ok(`${tag} 沒有橫向捲動`, shell.sw <= shell.iw, [shell.sw, shell.iw]);
    const app = await page.evaluate(SUMMARY, '#lpBody .psheet');
    ok(`${tag} 考點 ${ref.tp.length} 個、順序＝獨立頁`, JSON.stringify(app.tp) === JSON.stringify(ref.tp), [app.tp.length, ref.tp.length]);
    ok(`${tag} 判斷口訣＝獨立頁`, app.rules.length === ref.rules.length && app.rules.every((r, i) => r === ref.rules[i]), app.rules.length);
    ok(`${tag} 題號按鈕 ${ref.qb.length} 個＝獨立頁`, JSON.stringify(app.qb) === JSON.stringify(ref.qb), [app.qb.length, ref.qb.length]);
    ok(`${tag} 代表例題 ${ref.qv.length} 題＝獨立頁`, JSON.stringify(app.qv) === JSON.stringify(ref.qv), [app.qv.length, ref.qv.length]);
    ok(`${tag} 零碎速記 ${ref.misc} 行＝獨立頁`, app.misc === ref.misc && ref.misc > 0, [app.misc, ref.misc]);
    ok(`${tag} 目錄＝獨立頁`, JSON.stringify(app.toc) === JSON.stringify(ref.toc), app.toc);
    ok(`${tag} 作答前不顯示答案與詳解`, !app.shown.length, app.shown);
    const fonts = await page.evaluate(() => ({ body: getComputedStyle(document.querySelector('.psheet .tp h3')).fontFamily, rule: getComputedStyle(document.querySelector('.psheet .rule')).fontFamily, opt: getComputedStyle(document.querySelector('.psheet .qv .opt, .psheet .qv button')).fontFamily, title: getComputedStyle(document.querySelector('.lp-title b')).fontFamily }));
    ok(`${tag} 內容字型為標楷體（標題、口訣、題目按鈕）`, [fonts.body, fonts.rule, fonts.opt].every(f => f.startsWith(FONT0) && /標楷體/.test(f)), fonts);
    ok(`${tag} 課程標題列不受影響（不是被強制標楷體）`, !fonts.title.startsWith(FONT0), fonts.title);
    if (mode === 'mobile') await page.screenshot({ path: path.join(SHOT, `${L.id}-390.png`) });
    if (mode === 'desktop') await page.screenshot({ path: path.join(SHOT, `${L.id}-desktop.png`) });

    // 作答：第一題單選例題按正確答案
    const single = await page.evaluate(() => { const s = [...document.querySelectorAll('.psheet .qv[data-q]')].find(s => s.querySelectorAll('.answers .opt').length); return s && { id: s.dataset.q, ans: Store.Q[s.dataset.q].answer }; });
    if (single) {
      // Space／Enter 在答案按鈕上不能觸發「完成本課」
      await page.focus(`.psheet .qv[data-q="${single.id}"] .answers .opt`);
      await page.keyboard.press('Enter');
      const still = await page.evaluate(() => !!document.querySelector('#lpBody .psheet'));
      ok(`${tag} 在例題按鈕上按 Enter 不會離開／完成本課`, still);
      const qid = single.id;
      const before = await page.evaluate(id => (Store.qstats && Store.qstats[id] || {}).a || 0, qid).catch(() => 0);
      if (!(await page.evaluate(id => !!document.querySelector(`.psheet .qv[data-q="${id}"] .verdict`), qid))) {
        const L2 = typeof single.ans === 'number' ? 'ABCDE'[single.ans] : single.ans;
        await page.click(`.psheet .qv[data-q="${qid}"] .answers .opt[data-l="${L2}"]`);
      }
      const r = await page.evaluate(id => { const s = document.querySelector(`.psheet .qv[data-q="${id}"]`); const k = Object.keys(localStorage).find(k => /^qg_.+_qstats$/.test(k)); return { v: (s.querySelector('.verdict') || {}).textContent || '', ex: !!s.querySelector('.explain'), st: k && JSON.parse(localStorage.getItem(k))[id], inLesson: !!document.querySelector('#lpBody .psheet') }; }, qid);
      ok(`${tag} 例題作答：顯示結果與詳解、寫進作答紀錄、仍在課內`, r.v && r.ex && r.st && r.st.a >= 1 && r.inLesson, { r, before });
    } else ok(`${tag} 有單選例題`, false);
    // 收藏例題
    const favId = app.qv[app.qv.length - 1];
    await page.click(`.psheet .qv[data-q="${favId}"] [data-fav-toggle]`);
    ok(`${tag} 例題收藏寫進 App 收藏（Store.isFavorite）`, await page.evaluate(id => Store.isFavorite(id) && !!JSON.parse(Store.exportAll()).favorites.items[id], favId), favId);
    // 目錄：頁內捲動、不改網址
    const hash0 = await page.evaluate(() => location.hash);
    const lastToc = ref.toc[ref.toc.length - 1];
    await page.click(`.psheet .toc a[href="${lastToc}"]`); await page.waitForTimeout(900);
    const tocR = await page.evaluate(h => { const t = document.querySelector('.psheet ' + h).getBoundingClientRect(); const s = document.querySelector('.psheet .stick').getBoundingClientRect(), tb = document.querySelector('#topbar').getBoundingClientRect(); return { top: Math.round(t.top), hash: location.hash, inLesson: !!document.querySelector('#lpBody .psheet'), stick: Math.round(s.top), tb: Math.round(tb.bottom), below: t.top >= s.bottom - 2 }; }, lastToc);
    ok(`${tag} 目錄「${lastToc}」在頁內捲到該區、網址不變`, tocR.top >= 0 && tocR.top < 260 && tocR.below && tocR.hash === hash0 && tocR.inLesson, tocR);
    ok(`${tag} 捲動時目錄列黏在頂部工具列正下方`, Math.abs(tocR.stick - tocR.tb) <= 2, tocR);
    if (mode === 'mobile') await page.screenshot({ path: path.join(SHOT, `${L.id}-390-scrolled.png`) });
    // AI 脈絡：目前捲到的部分
    const ctxA = await page.evaluate(() => { const c = LEARN_UI.pageCtx(); return c && { label: c.label, has: /零碎|速記/.test(c.text), len: c.text.length, qid: c.qid }; });
    ok(`${tag} AI 脈絡附目前捲到的內容（零碎速記區）`, ctxA && ctxA.has && /考點整理/.test(ctxA.label) && !ctxA.qid, ctxA);
    // 題號 → 題目練習視窗
    const qbId = app.qb[0];
    await page.evaluate(id => document.querySelector(`.psheet .qb[data-q="${id}"]`).scrollIntoView({ block: 'center' }), qbId);
    await page.click(`.psheet .qb[data-q="${qbId}"]`);
    await page.waitForSelector('#modalRoot .modal-bg.psheet-mdl');
    const m = await page.evaluate(() => { const bg = [...document.querySelectorAll('#modalRoot .modal-bg')].pop(), box = bg.querySelector('.modal').getBoundingClientRect(); return { title: (bg.querySelector('h2') || {}).textContent, shown: !!bg.querySelector('.qwrap .explain, .qwrap .verdict'), fav: !!bg.querySelector('[data-fav-toggle]'), fit: box.left >= 0 && box.right <= innerWidth + 1, font: getComputedStyle(bg.querySelector('.qtext')).fontFamily }; });
    ok(`${tag} 題號開 App 題目練習視窗：作答前不露答案、有收藏、在畫面內、標楷體`, m.title === '題目練習' && !m.shown && m.fav && m.fit && m.font.startsWith(FONT0), m);
    const ctxB = await page.evaluate(() => { const c = LEARN_UI.pageCtx(); return c && { qid: c.qid, todo: c.todo }; });
    ok(`${tag} 練習視窗開著時 AI 脈絡附那一題（qid、還沒作答）`, ctxB && ctxB.qid === qbId && ctxB.todo === true, ctxB);
    await page.keyboard.press('Escape');
    const esc = await page.evaluate(() => ({ modal: !!document.querySelector('#modalRoot .modal-bg'), inLesson: !!document.querySelector('#lpBody .psheet') }));
    ok(`${tag} Esc 只關練習視窗、仍在課內`, !esc.modal && esc.inLesson, esc);

    // 小工具、AI、設定（在課內開）
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.click('#toolBtn');
    await page.click('#toolMenu #calcMini');
    await page.waitForTimeout(250);
    const calc = await page.evaluate(() => { const p = document.getElementById('calcPanel'); return !!p && !p.hidden && p.getBoundingClientRect().height > 50; });
    ok(`${tag} 課內打開 🧮 計算機`, calc);
    if (mode === 'mobile' && L.id === 'points') await page.screenshot({ path: path.join(SHOT, 'tools-calc-390.png') });
    await closeMenus(page);
    await page.click('#toolBtn'); await page.click('#toolMenu #padMini'); await page.waitForTimeout(250);
    const pad = await page.evaluate(() => { const p = document.getElementById('padPanel'); return !!p && !p.hidden; });
    ok(`${tag} 課內打開 📝 計算紙`, pad);
    if (mode === 'mobile' && L.id === 'class') await page.screenshot({ path: path.join(SHOT, 'tools-pad-390.png') });
    await closeMenus(page);
    await page.click('#toolBtn'); await page.click('#toolMenu #aiMini'); await page.waitForTimeout(400);
    const ai = await page.evaluate(() => { const p = document.getElementById('aiPanel'); const pg = p && p.querySelector('[data-act="page"]'); return { open: !!p && !p.hidden, page: !!pg, label: (pg && pg.nextElementSibling || {}).textContent || '' }; });
    ok(`${tag} 課內打開 💬 AI 助教，顯示「把這頁講得更好懂」與本課頁名`, ai.open && ai.page && /考點整理/.test(ai.label), ai);
    if (mode === 'mobile') await page.screenshot({ path: path.join(SHOT, `ai-${L.id}-390.png`) });
    await closeMenus(page);
    await page.click('#toolBtn'); await page.click('#toolMenu #setMini'); await page.waitForTimeout(400);
    const set = await page.evaluate(() => ({ lesson: !!document.querySelector('#lpBody'), settings: /設定/.test((document.querySelector('#screen h2, #screen h1') || {}).textContent || '') || !!document.querySelector('#screen [data-tab], #screen .settings, #screen input[type=range]') }));
    ok(`${tag} 課內打開 ⚙ 設定（切到設定頁）`, !set.lesson && set.settings, set);
    if (mode === 'mobile' && L.id === 'points') await page.screenshot({ path: path.join(SHOT, 'settings-390.png') });
    // 回到課：可以接著讀並完成本課；之後其他課字型不變
    await page.evaluate(({ id, i }) => { App.go('learn', { pack: id }); }, { id: UNIT, i: info.i });
    await page.click(`[data-play="${info.i}"]`); await page.waitForSelector('#lpBody .psheet');
    await page.click('#lpNext');
    await page.waitForSelector('.lp-done');
    const done = await page.evaluate(({ id, lid }) => { const d = JSON.parse(LEARN_UI.exportData ? JSON.stringify(LEARN_UI.exportData()) : '{}'); const st = (d.les || {})[`${id}/${lid}`]; return { st, title: document.querySelector('.lp-done h2').textContent, style: !!document.querySelector('style') && [...document.querySelectorAll('style')].some(s => s.textContent.includes('.psheet')) }; }, { id: UNIT, lid: L.id });
    ok(`${tag} 按「完成本課」完成、記錄進度；離開後 .psheet 樣式移除`, done.st && done.st.done >= 1 && /完成/.test(done.title) && !done.style, done);
    await page.click('#dBack');
    await page.click(`[data-play="${l1Font}"]`); await page.waitForSelector('#lpBody');
    const fontAfter = await page.evaluate(() => getComputedStyle(document.querySelector('#lpBody h3, #lpBody p')).fontFamily);
    ok(`${tag} 其他課（考前必讀）正文字型不受影響`, fontAfter === fontBefore, [fontBefore, fontAfter]);
    await page.click('#lpExit');
    ok(`${tag} 沒有頁面錯誤`, !errs.length, errs.slice(0, 4));
  } finally {
    await page.evaluate(bk => { localStorage.clear(); Object.entries(bk).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup).catch(() => { });
    await ctx.close();
  }
}

// 桌機鍵盤：焦點在頁面本身時 Space／Enter 不觸發「完成本課」，Space 照常捲動；焦點在「完成本課」按鈕上按 Enter 才完成
async function keyChecks(b) {
  const { ctx, page, errs } = await newPage(b, { width: 1280, height: 900 }, 'desktop');
  await openApp(page);
  const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
  try {
    for (const L of LESSONS) {
      const tag = `鍵盤 ${L.id}`;
      const i = await page.evaluate(({ id, lid }) => { App.go('learn', { pack: id }); return LEARN_UI.packs.find(x => x.id === id).lessons.findIndex(l => l.id === lid); }, { id: UNIT, lid: L.id });
      await page.click(`[data-play="${i}"]`); await page.waitForSelector('#lpBody .psheet .tp');
      await page.evaluate(() => scrollTo(0, 0));
      // 點正文（非互動元素）讓焦點回到頁面本身
      await page.click('.psheet .tp .rule', { position: { x: 2, y: 2 } });
      const foc = await page.evaluate(() => document.activeElement.tagName);
      const y0 = await page.evaluate(() => scrollY);
      await page.keyboard.press('Space'); await page.waitForTimeout(500);
      const a = await page.evaluate(() => ({ y: scrollY, inLesson: !!document.querySelector('#lpBody .psheet'), done: !!document.querySelector('.lp-done') }));
      ok(`${tag} 焦點在頁面（${foc}）按 Space：不完成本課、頁面往下捲`, foc === 'BODY' && a.inLesson && !a.done && a.y > y0, { a, y0, foc });
      await page.keyboard.press('Enter'); await page.waitForTimeout(300);
      const c = await page.evaluate(() => ({ inLesson: !!document.querySelector('#lpBody .psheet'), done: !!document.querySelector('.lp-done') }));
      ok(`${tag} 焦點在頁面按 Enter：不完成本課`, c.inLesson && !c.done, c);
      await page.focus('#lpNext'); await page.keyboard.press('Enter');
      const d = await page.waitForSelector('.lp-done', { timeout: 3000 }).then(() => true, () => false);
      ok(`${tag} 焦點在「完成本課」按鈕上按 Enter：照原生行為完成`, d);
      if (d) await page.click('#dBack');
    }
    // 其他一般課照舊：Enter 仍可繼續
    const j = await page.evaluate(id => { App.go('learn', { pack: id }); return LEARN_UI.packs.find(x => x.id === id).lessons.findIndex(l => l.id === 'l1'); }, UNIT);
    await page.click(`[data-play="${j}"]`); await page.waitForSelector('#lpCnt');
    const c0 = await page.evaluate(() => document.querySelector('#lpCnt').textContent);
    await page.evaluate(() => document.activeElement && document.activeElement.blur && document.activeElement.blur());
    await page.keyboard.press('Enter'); await page.waitForTimeout(400);
    const c1 = await page.evaluate(() => document.querySelector('#lpCnt').textContent);
    ok('鍵盤 其他課（l1）Enter 仍會「繼續」到下一頁', c0 !== c1, [c0, c1]);
    ok('鍵盤 沒有頁面錯誤', !errs.length, errs.slice(0, 4));
  } finally {
    await page.evaluate(bk => { localStorage.clear(); Object.entries(bk).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup).catch(() => { });
    await ctx.close();
  }
}

// 舊存檔：launch 時代看過 points／class（D.les 只有 done:1）、其他課有進行中進度、有收藏
async function oldSaveChecks(b) {
  const { ctx, page, errs } = await newPage(b, { width: 390, height: 844 }, 'mobile');
  await openApp(page);
  const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
  try {
    const prep = await page.evaluate(id => {
      const p = LEARN_UI.packs.find(x => x.id === id), q = Object.keys(Store.Q).find(x => /^physopt/.test(x));
      const learnKey = SKEY('learn');
      const D = LEARN_UI.exportData();   // 記憶體裡的同一份（避免重整前被自動存檔蓋掉），改完也寫回 localStorage
      D.les = D.les || {};
      D.les[id + '/points'] = { i: 0, done: 1, best: 0 };                      // launch 時代只打開過
      D.les[id + '/class'] = { i: 0, done: 1, best: 2, last: 1765000000000 };   // v229 起正式完成過（有 last）
      D.les[id + '/l1'] = { i: 0, done: 1, best: 0 };                           // 其他課同形狀的紀錄不受影響
      D.les[id + '/l2'] = { i: 3, done: 0, best: 0, run: { ok: 1, n: 1, sub: 0, pk: {}, t0: Date.now(), far: 3 } };
      localStorage.setItem(learnKey, JSON.stringify(D));
      Store.setFavorite(q, true);
      return { id, learnKey, q, fav: Store.isFavorite(q), n: p.lessons.length };
    }, UNIT);
    await page.reload(); await page.waitForFunction(id => typeof App !== 'undefined' && document.querySelector('#screen .panel') && LEARN_UI.packs && LEARN_UI.packs.some(x => x.id === id), UNIT);
    const r = await page.evaluate(({ id, q }) => {
      const d = LEARN_UI.exportData(), p = LEARN_UI.packs.find(x => x.id === id);
      App.go('learn', { pack: id });
      const rows = [...document.querySelectorAll('.lles')].map(x => x.textContent.replace(/\s+/g, ' ').slice(0, 40));
      return { l2: d.les[id + '/l2'], pts: d.les[id + '/points'], cls: d.les[id + '/class'], l1: d.les[id + '/l1'], fav: Store.isFavorite(q), rows: rows.length, n: p.lessons.length, ptsDone: (document.querySelectorAll('.lles')[p.lessons.findIndex(l => l.id === 'points')] || {}).className || '' };
    }, prep);
    ok('舊存檔 載入後其他課進行中進度保留（l2 第 4 步）', r.l2 && r.l2.i === 3 && r.l2.run && r.l2.run.far === 3, r.l2);
    ok('舊存檔 launch 時代只打開過的 points 改記為未完成（列表不是已完成）', r.pts && r.pts.done === 0 && !/\bdone\b/.test(r.ptsDone), [r.pts, r.ptsDone]);
    ok('舊存檔 正式完成過（有 last）的 class 仍記為完成', r.cls && r.cls.done === 1 && r.cls.best === 2, r.cls);
    ok('舊存檔 其他課（l1，同樣沒有 last）的完成紀錄不動', r.l1 && r.l1.done === 1, r.l1);
    ok('舊存檔 收藏保留', prep.fav === undefined || r.fav === prep.fav, [prep.fav, r.fav]);
    ok('舊存檔 課程列表正常顯示全部課', r.rows === r.n, [r.rows, r.n]);
    const i = await page.evaluate(id => LEARN_UI.packs.find(x => x.id === id).lessons.findIndex(l => l.id === 'points'), UNIT);
    await page.click(`[data-play="${i}"]`);
    const opened = await page.waitForSelector('#lpBody .psheet .tp', { timeout: 5000 }).then(() => true, () => false);
    ok('舊存檔 已看過的 points 課可以開（原生課程）', opened);
    const g0 = await page.evaluate(() => Store.profile.gems);
    await page.click('#lpNext'); await page.waitForSelector('.lp-done');
    const fin = await page.evaluate(({ id, g0 }) => ({ gain: Store.profile.gems - g0, first: C.GEMS.learn.first, st: LEARN_UI.exportData().les[id + '/points'], txt: document.querySelector('.lp-done').textContent.replace(/\s+/g, ' ') }), { id: UNIT, g0 });
    ok('舊存檔 points 第一次按「完成本課」拿首次完成獎勵（魂晶≥首次固定值、帳號經驗 +25）', fin.gain >= fin.first && /帳號經驗 \+25/.test(fin.txt) && !/重上/.test(fin.txt) && fin.st.done === 1 && fin.st.last, fin);
    await page.click('#dBack');
    const j = await page.evaluate(id => LEARN_UI.packs.find(x => x.id === id).lessons.findIndex(l => l.id === 'l2'), UNIT);
    if (await page.$('#lpExit')) await page.click('#lpExit');
    await page.click(`[data-play="${j}"]`); await page.waitForSelector('#lpCnt');
    const cnt = await page.evaluate(() => document.querySelector('#lpCnt').textContent);
    await page.click('#lpExit');
    const ptsAfter = await page.evaluate(id => LEARN_UI.exportData().les[id + '/points'], UNIT);
    ok('舊存檔 完成後重新整理不會又被當成未完成（有 last）', ptsAfter && ptsAfter.done === 1 && ptsAfter.last, ptsAfter);
    ok('舊存檔 l2 接著第 4 步', /^4 \//.test(cnt), cnt);
    ok('舊存檔 沒有頁面錯誤', !errs.length, errs.slice(0, 4));
  } finally {
    await page.evaluate(bk => { localStorage.clear(); Object.entries(bk).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup).catch(() => { });
    await ctx.close();
  }
}

(async () => {
  fs.mkdirSync(SHOT, { recursive: true }); fs.mkdirSync(path.dirname(RESULT), { recursive: true });
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true });
  try {
    // 獨立頁（備援）仍可開，取內容當基準
    const REF = {};
    for (const L of LESSONS) {
      const { ctx, page, errs } = await newPage(b, { width: 390, height: 844 }, 'mobile');
      await page.goto(fileURL(path.join(ROOT, L.page)));
      await page.waitForFunction(() => window.EXAM_POINTS || window.CLASS_POINTS);
      REF[L.id] = await page.evaluate(SUMMARY, 'main');
      ok(`獨立頁 ${L.page} 仍可開（備援）`, REF[L.id].tp.length > 20 && !errs.length, errs.slice(0, 3));
      await ctx.close();
    }
    for (const [mode, vp] of [['desktop', { width: 1280, height: 900 }], ['mobile', { width: 390, height: 844 }]])
      for (const L of LESSONS) { try { await lessonChecks(b, mode, vp, L, REF[L.id]); } catch (e) { ok(`${mode} ${L.id} 測試流程例外`, false, String(e && e.stack || e).slice(0, 600)); } }
    try { await keyChecks(b); } catch (e) { ok('鍵盤 測試流程例外', false, String(e && e.stack || e).slice(0, 600)); }
    try { await oldSaveChecks(b); } catch (e) { ok('舊存檔 測試流程例外', false, String(e && e.stack || e).slice(0, 600)); }
  } finally { await b.close(); }
  fs.writeFileSync(RESULT, JSON.stringify({ date: new Date().toISOString(), pass, fail, failed: checks.filter(c => !c.ok), checks }, null, 1));
  console.log(JSON.stringify({ pass, fail }));
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
