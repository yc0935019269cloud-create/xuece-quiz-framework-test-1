// 考點總整理單頁（exam-points.html、class-points.html）共用檢查：代表例題與題號視窗用 App 的題目元件，收藏／作答寫進 App 同一份存檔。
// 由 points-check.cjs 與 class-check.cjs 呼叫。
const path = require('path'), url = require('url');
const FONT0 = 'DFKai-SB';
const plain = s => String(s).replace(/\*\*/g, '').replace(/`/g, '').replace(/\|/g, '').replace(/:?-{3,}:?/g, '').replace(/^\s*[-*] /gm, '').replace(/\s+/g, '');
const txt = x => Array.isArray(x) ? x.join('\n') : String(x);
const stemText = q => txt(q.stem).replace(/^【[^】]*】\s*/, '');
const favKey = () => Object.keys(localStorage).find(k => /^qg_.+_favorites$/.test(k));

// 頁面內：例題元件、作答、收藏、題號視窗、字型
async function pageQV(page, ok, tag, BANK, { shot, mode, qbSel }) {
  const ex = await page.evaluate(() => [...document.querySelectorAll('.qv[data-q]')].map(s => ({
    id: s.dataset.q, box: !!s.querySelector('.qbox'), text: (s.querySelector('.qtext') || {}).innerText || '',
    opts: [...s.querySelectorAll('.answers .opt')].map(b => b.innerText), fill: !!s.querySelector('.answers input'),
    fav: !!s.querySelector('[data-fav-toggle]'), wb: !!s.querySelector('[data-wrong-toggle]'),
    shown: !!s.querySelector('.explain, .verdict, .opt.correct'),
  })));
  ok(`${tag} 每個代表例題都用 App 題目元件畫出（含收藏、錯題本按鈕）`, ex.length > 0 && ex.every(e => e.box && e.fav && e.wb), ex.filter(e => !(e.box && e.fav && e.wb)).map(e => e.id));
  ok(`${tag} 作答前不顯示答案與詳解`, ex.every(e => !e.shown), ex.filter(e => e.shown).map(e => e.id));
  const badStem = ex.filter(e => { const q = BANK[e.id]; return !q || !plain(e.text).includes(plain(stemText(q))); }).map(e => e.id);
  ok(`${tag} 例題題幹＝題庫原文`, !badStem.length, badStem.slice(0, 5));
  const badOpt = ex.filter(e => { const q = BANK[e.id]; const ch = q.choices || []; return q.type === 'single' ? e.opts.length !== ch.length || e.opts.some((o, i) => !plain(o).includes(plain(ch[i]))) : e.opts.length !== 0; }).map(e => e.id);
  ok(`${tag} 例題選項＝題庫原文`, !badOpt.length, badOpt.slice(0, 5));
  // 單選例題：點正確答案 → 答對、出現詳解、作答紀錄寫進 App 存檔（同一個 qstats）
  const single = ex.find(e => BANK[e.id].type === 'single');
  if (single) {
    const key = BANK[single.id].answer;
    await page.click(`.qv[data-q="${single.id}"] .answers .opt[data-l="${key}"]`);
    const r = await page.evaluate(id => { const s = document.querySelector(`.qv[data-q="${id}"]`); const k = Object.keys(localStorage).find(k => /^qg_.+_qstats$/.test(k)); const st = k && JSON.parse(localStorage.getItem(k))[id]; return { v: (s.querySelector('.verdict') || {}).textContent || '', ex: !!s.querySelector('.explain'), st }; }, single.id);
    ok(`${tag} 單選例題作答：答對、顯示詳解、寫進作答紀錄（格式 a/c/w/last/t）`, /答對/.test(r.v) && r.ex && r.st && r.st.a >= 1 && r.st.c >= 1 && 'last' in r.st && 't' in r.st && 'w' in r.st, r);
    if (mode === 'mobile') { await page.evaluate(id => document.querySelector(`.qv[data-q="${id}"]`).closest('.tp').scrollIntoView({ block: 'start' }), single.id); await page.waitForTimeout(150); await page.screenshot({ path: path.join(shot, 'mobile-answered.png') }); }
  }
  const fill = ex.find(e => BANK[e.id].type === 'fill' && e.fill);
  if (fill) {
    await page.fill(`.qv[data-q="${fill.id}"] .answers input`, String(BANK[fill.id].answer));
    await page.click(`.qv[data-q="${fill.id}"] .answers button`);
    const v = await page.evaluate(id => (document.querySelector(`.qv[data-q="${id}"] .verdict`) || {}).textContent || '', fill.id);
    ok(`${tag} 填答例題作答：輸入題庫答案判為答對`, /答對/.test(v), v);
  }
  const open = ex.find(e => BANK[e.id].type === 'open');
  if (open) {
    await page.click(`.qv[data-q="${open.id}"] .answers button.gold`);
    const r = await page.evaluate(id => (document.querySelector(`.qv[data-q="${id}"] .answers .explain`) || {}).innerText || '', open.id);
    ok(`${tag} 問答例題：按揭曉答案後顯示題庫參考答案`, plain(r).includes(plain(txt(BANK[open.id].answer)).slice(0, 20)), r.slice(0, 80));
    await page.click(`.qv[data-q="${open.id}"] .answers .px-btn.green`);
    ok(`${tag} 問答例題：自評後記錄`, await page.evaluate(id => /自評答對/.test((document.querySelector(`.qv[data-q="${id}"] .verdict`) || {}).textContent || ''), open.id));
  }
  // 收藏例題 → 同一份 favorites 存檔
  const favId = ex[ex.length - 1].id;
  await page.click(`.qv[data-q="${favId}"] [data-fav-toggle]`);
  const fv = await page.evaluate(id => { const k = Object.keys(localStorage).find(k => /^qg_.+_favorites$/.test(k)); const f = k && JSON.parse(localStorage.getItem(k)); return { k, has: !!(f && f.items && f.items[id]), btn: document.querySelector(`.qv[data-q="${id}"] [data-fav-toggle]`).textContent }; }, favId);
  ok(`${tag} 例題按「☆ 收藏」寫進 App 收藏存檔（qg_<題庫>_favorites）`, fv.has && /已收藏/.test(fv.btn), fv);
  // 題號按鈕 → App 的題目練習視窗
  const qid = await page.getAttribute(qbSel, 'data-q'), q = BANK[qid];
  await page.click(qbSel);
  await page.waitForSelector('#modalRoot .modal-bg');
  const m = await page.evaluate(() => { const bg = [...document.querySelectorAll('#modalRoot .modal-bg')].pop(), box = bg.querySelector('.modal').getBoundingClientRect(), x = bg.querySelector('.close'); return { title: (bg.querySelector('h2') || {}).textContent, text: (bg.querySelector('.qtext') || {}).innerText || '', shown: !!bg.querySelector('.qwrap .explain, .qwrap .verdict'), fav: !!bg.querySelector('[data-fav-toggle]'), fit: box.left >= 0 && box.right <= innerWidth + 1, x: !!x, font: getComputedStyle(bg.querySelector('.qtext')).fontFamily, bw: bg.querySelector('.modal').scrollWidth <= bg.querySelector('.modal').clientWidth + 1 }; });
  ok(`${tag} 題號開 App「題目練習」視窗：題幹＝題庫、作答前不露答案、有收藏鈕、在畫面內`, m.title === '題目練習' && plain(m.text).includes(plain(stemText(q))) && !m.shown && m.fav && m.fit && m.x && m.bw, m);
  ok(`${tag} 練習視窗字型為標楷體優先`, m.font.startsWith(FONT0), m.font);
  await page.click('#modalRoot .modal-bg:last-child [data-fav-toggle]');
  const mf = await page.evaluate(id => { const k = Object.keys(localStorage).find(k => /^qg_.+_favorites$/.test(k)); return !!JSON.parse(localStorage.getItem(k)).items[id]; }, qid);
  ok(`${tag} 練習視窗按收藏寫進 App 收藏存檔`, mf, qid);
  if (mode === 'mobile') await page.screenshot({ path: path.join(shot, 'mobile-modal.png') });
  await page.click('#modalRoot .modal-bg:last-child .close');
  ok(`${tag} 練習視窗按 ✕ 關閉`, await page.evaluate(() => !document.querySelector('#modalRoot .modal-bg')));
  await page.click(qbSel); await page.waitForSelector('#modalRoot .modal-bg'); await page.keyboard.press('Escape');
  ok(`${tag} 練習視窗 Esc 關閉`, await page.evaluate(() => !document.querySelector('#modalRoot .modal-bg')));
  await page.click(qbSel); await page.waitForSelector('#modalRoot .modal-bg'); await page.mouse.click(2, 300);
  ok(`${tag} 練習視窗點背景關閉、頁面恢復捲動`, await page.evaluate(() => !document.querySelector('#modalRoot .modal-bg') && getComputedStyle(document.documentElement).overflow !== 'hidden'));
  const f = await page.evaluate(() => [getComputedStyle(document.body).fontFamily, getComputedStyle(document.querySelector('h1')).fontFamily, getComputedStyle(document.querySelector('.rule')).fontFamily, getComputedStyle(document.querySelector('.qv .opt, .qv button')).fontFamily]);
  ok(`${tag} 整頁字型（本文、標題、口訣、題目按鈕）為指定標楷體字型串`, f.every(x => x.startsWith(FONT0) && /BiauKai/.test(x) && /標楷體/.test(x) && /Kaiti TC/.test(x) && /serif$/.test(x)), f);
  return { favId, modalFav: qid, answered: single && single.id };
}

// App：在單頁收藏的題目，App 收藏清單看得到（獨立開啟後再開 App；以及 App 外框中收藏、App 不用重整就同步）
async function appFav(page, ok, tag, ids, shot, mode) {
  const r = await page.evaluate(ids => ({ fav: ids.map(id => Store.isFavorite(id)), exp: ids.map(id => !!JSON.parse(Store.exportAll()).favorites.items[id]), list: Store.filter({ favorites: 'saved' }).map(q => q.id) }), ids);
  ok(`${tag} App Store 讀到單頁的收藏、exportAll（雲端同步內容）也帶到`, r.fav.every(Boolean) && r.exp.every(Boolean) && ids.every(id => r.list.includes(id)), r);
  await page.evaluate(() => App.go('bank', { favorites: 'saved' }));
  await page.waitForTimeout(400);
  const shown = await page.evaluate(ids => ids.map(id => !!document.querySelector(`#screen [data-fav-id="${id}"]`)), ids);
  ok(`${tag} App 題庫「★ 全部收藏」清單顯示這些題`, shown.every(Boolean), shown);
  if (shot) { await page.evaluate(id => { const el = document.querySelector(`#screen [data-fav-id="${id}"]`); el && el.closest('.bank-card, .card, article, li, .panel > div') ? el.closest('.bank-card, .card, article, li, .panel > div').scrollIntoView({ block: 'center' }) : el && el.scrollIntoView({ block: 'center' }); }, ids[0]); await page.waitForTimeout(150); await page.screenshot({ path: path.join(shot, `app-favorites-${mode}.png`) }); }
}

module.exports = { pageQV, appFav, plain, txt, stemText, FONT0 };
