// 手機寬度超寬檢查（v233）
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/layout-width-qa/check.cjs [--out 資料夾] [--widths 390,360] [--pages home,battle,...] [--label after]
// 偵測方式（兩種都量）：
//   1. 每個可見元素 getBoundingClientRect() 左右超出視窗（排除「本來就會橫向捲動／刻意裁切、且自己沒有超出視窗」的容器內部）。
//      #app 的 overflow-x: clip 不算裁切容器，所以被 clip 切掉的內容一樣會被抓到。
//   2. 暫時拿掉 #app 的 clip，量 document.documentElement.scrollWidth 是否 > 視窗寬。
// 每個頁面存截圖（<out>/<label>-<寬>-<頁面>.png），結果寫 <out>/<label>.json。
// 獨立 context、file://，先備份 localStorage 最後還原。
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
const ROOT = path.resolve(__dirname, '../..');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const OUT = path.resolve(ROOT, arg('out', '.workers/evidence/physopt-width2'));
const LABEL = arg('label', 'run');
const WIDTHS = arg('widths', '390,360').split(',').map(Number);
// battle:<題目 id>＝深淵遠征作答該題、等詳解出現後量；free:<id>＝自由遠征；practice:<id>＝題目練習視窗作答後量；*-frame／*-page 的 -answered 版本＝在考點頁把題目都作答後量
const Q_CODE = 'physopt-teachersite-u8-106110-3', Q_CODE2 = 'physopt-teachersite-u8-106110-36';
const ALL = ['home', 'learn-list', 'learn-pack', 'learn-lesson', 'learn-lesson-answered', 'learn-notes', 'bank', 'bank-practice', 'wrong', 'battle', 'battle:' + Q_CODE, 'battle:' + Q_CODE2, 'battle:LONGEST', 'battle:LONGTAG', 'free:' + Q_CODE, 'practice:' + Q_CODE, 'preview-modal', 'fav-modal', 'points-frame', 'points-frame-answered', 'class-frame', 'class-frame-answered', 'points-page', 'points-page-answered', 'class-page'];
const PAGES = arg('pages', ALL.join(',')).split(',');
fs.mkdirSync(OUT, { recursive: true });

// 在頁面裡執行的量測
function measure() {
  const W = document.documentElement.clientWidth, bad = [];
  const desc = el => { let s = el.tagName.toLowerCase(); if (el.id) s += '#' + el.id; if (el.classList.length) s += '.' + [...el.classList].slice(0, 3).join('.'); return s; };
  const pathOf = el => { const a = []; for (let e = el; e && e !== document.body && a.length < 5; e = e.parentElement) a.unshift(desc(e)); return a.join(' > '); };
  const over = r => r.right > W + 1 || r.left < -1;
  const vis = el => { const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const els = [...document.querySelectorAll('body *')].filter(el => !el.closest('svg') || el.tagName.toLowerCase() === 'svg');
  const set = new Set();
  for (const el of els) {
    if (!vis(el)) continue;
    const r = el.getBoundingClientRect();
    if (!over(r)) continue;
    // 祖先是捲動／裁切容器且容器本身在視窗內 → 刻意的，不算
    let ok = false;
    for (let a = el.parentElement; a && a !== document.body && a !== document.documentElement; a = a.parentElement) {
      if (a.id === 'app') continue;
      const ox = getComputedStyle(a).overflowX;
      if (ox !== 'visible' && !over(a.getBoundingClientRect())) { ok = true; break; }
    }
    if (ok) continue;
    if (getComputedStyle(el).position === 'fixed' && (r.left >= W || r.right <= 0)) continue; // 整個放在畫面外的隱藏面板
    set.add(el);
  }
  for (const el of set) {
    const r = el.getBoundingClientRect();
    const leaf = ![...el.children].some(c => set.has(c));
    bad.push({ el: pathOf(el), right: Math.round(r.right), left: Math.round(r.left), w: Math.round(r.width), leaf, text: leaf ? (el.textContent || '').trim().slice(0, 40) : undefined });
  }
  const app = document.getElementById('app'), old = app ? app.style.overflowX : '';
  if (app) app.style.overflowX = 'visible';
  const sw = document.documentElement.scrollWidth;
  if (app) app.style.overflowX = old;
  return { W, scrollWidthNoClip: sw, count: bad.length, leaves: bad.filter(x => x.leaf), all: bad };
}

async function answer(scope) {
  const o = scope.locator('.opt:not([disabled])').first();
  if (await o.count()) { await o.click(); const c = scope.locator('.confirm'); if (await c.count() && await c.first().isVisible()) await c.first().click(); }
  await scope.page().waitForTimeout(900);
}
async function answerAll(frameOrPage) {
  // 考點頁：把每個題目元件都作答（選第一個選項）
  await frameOrPage.evaluate(() => { document.querySelectorAll('.qv').forEach(qv => { const o = qv.querySelector('.opt:not([disabled])'); if (o) o.click(); const c = qv.querySelector('.confirm'); if (c && c.offsetParent) c.click(); }); });
  await new Promise(r => setTimeout(r, 1200));
}
async function setup(page, full) {
  const [name, qarg] = full.split(/:(.*)/s);
  const ev = (f, a) => page.evaluate(f, a);
  const toScreen = async () => { await page.waitForTimeout(400); };
  switch (name) {
    case 'home': await ev(() => App.go('hub')); return toScreen();
    case 'learn-list': await ev(() => App.go('learn', { tab: 'courses' })); return toScreen();
    case 'learn-notes': await ev(() => App.go('learn', { tab: 'notes' })); await page.waitForTimeout(300);
      await ev(() => document.querySelectorAll('#learnBody details').forEach((d, i) => { if (i < 6) d.open = true; })); return toScreen();
    case 'learn-pack': await ev(() => App.go('learn', { pack: 'physopt-final' })); return toScreen();
    case 'learn-lesson': {
      // 課名最長的一般課（physopt）
      const pick = await ev(() => { let best = null; for (const p of LEARN_UI.packs) { if (p.subject !== 'physopt') continue; p.lessons.forEach((l, i) => { if (!l.launch && (!best || l.title.length > best.t.length)) best = { p: p.id, i, t: l.title }; }); } return best; });
      await ev(id => App.go('learn', { pack: id }), pick.p); await page.waitForTimeout(300);
      await page.click(`[data-play="${pick.i}"]`); await page.waitForTimeout(600); return;
    }
    case 'bank': await ev(() => App.go('bank')); return toScreen();
    case 'wrong': await ev(() => { const q = QB.questions.find(q => /老師抓的/.test(Store.EX[q.exam]?.name || '')); Store.setWrongbook(q.id, true); App.go('wrong'); }); return toScreen();
    case 'battle': case 'free': {
      const qid = await ev(([mode, want]) => {
        U.clearModals();
        const lab = q => QV.exLabel(Store.EX[q.exam]).length + String(q.n).length;
        const qs = QB.questions.filter(q => q.type === 'single' && Store.EX[q.exam] && !q.group);
        let q;
        if (!want) q = qs.slice().sort((a, b) => lab(b) - lab(a)).find(q => /老師抓的/.test(Store.EX[q.exam].name));
        else if (want === 'LONGEST') q = qs.slice().sort((a, b) => lab(b) - lab(a))[0];
        else if (want === 'LONGTAG') q = qs.slice().sort((a, b) => String(b.tag || '').length - String(a.tag || '').length)[0];
        else q = Store.Q[want];
        const cfg = { mode: mode === 'free' ? 'short' : 'abyss', title: 'QA', subjects: [Store.EX[q.exam].subj], exams: [q.exam], types: ['single'], pref: 'rand', diff: 0 };
        const r = mode === 'free' ? Run.create(cfg, [q.id]) : Run.create(cfg);
        r.spawn(); r.s.curQ = q.id; if (r.s.mon) r.s.mon.hp = r.s.mon.maxHp = 100000; RunUI.start(r);
        return q.id;
      }, [name, qarg]);
      await page.waitForTimeout(700);
      await ev(() => U.clearModals()); // 自由遠征開場提示視窗
      if (qarg) { await answer(page.locator('#qpanel')); }
      return qid;
    }
    case 'practice': {
      await ev(() => App.go('bank')); await page.waitForTimeout(300);
      await ev(id => QV.practiceModal(Store.Q[id]), qarg); await page.waitForTimeout(500);
      await answer(page.locator('.modal').last()); return;
    }
    case 'bank-practice': {
      await ev(() => App.go('bank')); await page.waitForTimeout(400);
      const b = page.locator('#screen [data-practice], #screen button:has-text("練習此題")').first();
      if (await b.count()) { await b.click(); await page.waitForTimeout(500); await answer(page.locator('.modal').last()); }
      return;
    }
    case 'learn-lesson-answered': {
      // 生理光學課程中第一個有檢核題的頁面：跳到該頁、作答
      // 找一課：檢核題（單選）之前都是概念卡，按「繼續」就走得到
      const pick = await ev(() => { for (const p of LEARN_UI.packs) { if (p.subject !== 'physopt') continue; for (let i = 0; i < p.lessons.length; i++) { const st = p.lessons[i].steps || []; const k = st.findIndex(s => s.type === 'check' && Array.isArray(s.choices)); if (k > 0 && st.slice(0, k).every(s => s.type === 'card' || s.type === 'intro')) return { p: p.id, i, k }; } } return null; });
      await ev(id => App.go('learn', { pack: id }), pick.p); await page.waitForTimeout(300);
      await page.click(`[data-play="${pick.i}"]`); await page.waitForTimeout(600);
      for (let k = 0; k < pick.k + 2; k++) {
        if (await page.locator('.lp .opt:not([disabled])').count()) { await page.locator('.lp .opt:not([disabled])').first().click(); await page.waitForTimeout(900); break; }
        const nx = page.locator('#lpNext'); if (!(await nx.count()) || await nx.isDisabled()) break; await nx.click(); await page.waitForTimeout(250);
      }
      return;
    }
    case 'practice-modal': case 'preview-modal': case 'fav-modal': {
      await ev(() => App.go('bank')); await page.waitForTimeout(300);
      await ev(n => { const lab = q => QV.exLabel(Store.EX[q.exam]).length; const qs = QB.questions.filter(q => Store.EX[q.exam] && /老師抓的/.test(Store.EX[q.exam].name)).sort((a, b) => lab(b) - lab(a)); const q = qs[0]; if (n === 'preview-modal') QV.previewModal(q); else QV.practiceModal(q); }, name);
      await page.waitForTimeout(500);
      if (name === 'fav-modal') { await page.locator('.modal [data-fav-folders]').first().click(); await page.waitForTimeout(400); }
      return;
    }
    case 'points-frame': case 'class-frame': case 'points-frame-answered': case 'class-frame-answered': {
      await ev(() => App.go('learn', { pack: 'physopt-final' })); await page.waitForTimeout(300);
      const id = /^points/.test(name) ? 'points' : 'class';
      const i = await ev(id => LEARN_UI.packs.find(x => x.id === 'physopt-final').lessons.findIndex(l => l.id === id), id);
      await page.click(`[data-play="${i}"]`); await page.waitForSelector('.launch-ov iframe'); await page.waitForTimeout(2500);
      if (/answered/.test(name)) { const fr = page.frames().find(f => f.parentFrame() === page.mainFrame() && /points\.html/.test(f.url())); if (fr) await answerAll(fr); }
      return;
    }
  }
}

(async () => {
  const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true });
  const result = { at: new Date().toISOString(), label: LABEL, pages: {} };
  const errs = [];
  for (const W of WIDTHS) {
    const ctx = await browser.newContext({ viewport: { width: W, height: 800 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
    const page = await ctx.newPage();
    page.on('pageerror', e => errs.push(`${W} ${e}`));
    await page.goto(pathToFileURL(path.join(ROOT, 'index.html')).href);
    await page.waitForFunction(() => typeof App !== 'undefined' && typeof Store !== 'undefined' && document.querySelector('#screen'));
    const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
    await page.evaluate(() => { try { VOL.set('muted', true); } catch (e) {} });
    try {
      for (const name of PAGES) {
        const key = `${W}-${name.replace(/[^\w.-]+/g, '_')}`;
        try {
          if (/-page(-answered)?$/.test(name)) {
            const p2 = await ctx.newPage();
            await p2.goto(pathToFileURL(path.join(ROOT, `lab/physopt/${/^points/.test(name) ? 'exam-points' : 'class-points'}.html`)).href);
            await p2.waitForTimeout(2500);
            if (/answered/.test(name)) await answerAll(p2);
            const m = await p2.evaluate(measure);
            await p2.screenshot({ path: path.join(OUT, `${LABEL}-${key}.png`) });
            result.pages[key] = m; await p2.close();
          } else {
            await page.evaluate(() => { try { U.clearModals(); document.querySelectorAll('.launch-ov').forEach(x => x.remove()); } catch (e) {} });
            const qid = await setup(page, name);
            const m = await page.evaluate(measure);
            if (typeof qid === 'string') m.qid = qid;
            if (/-frame(-answered)?$/.test(name)) {
              const fr = page.frames().find(f => f.parentFrame() === page.mainFrame() && /points\.html/.test(f.url()));
              if (fr) m.frame = await fr.evaluate(measure);
            }
            await page.screenshot({ path: path.join(OUT, `${LABEL}-${key}.png`), fullPage: true });
            result.pages[key] = m;
          }
          const m = result.pages[key];
          console.log(`${key}: 超寬 ${m.count} 個元素（葉 ${m.leaves.length}）、拿掉 clip scrollWidth ${m.scrollWidthNoClip}/${m.W}${m.frame ? `；外框內 ${m.frame.count}、${m.frame.scrollWidthNoClip}/${m.frame.W}` : ''}`);
          for (const x of m.leaves.slice(0, 6)) console.log(`   ${x.el}  right=${x.right} ${x.text || ''}`);
        } catch (e) { result.pages[key] = { error: String(e) }; console.log(`${key}: ERROR ${e}`); }
      }
    } finally {
      await page.evaluate(b => { localStorage.clear(); Object.entries(b).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup);
      await ctx.close();
    }
  }
  await browser.close();
  const tot = Object.values(result.pages).reduce((s, m) => s + (m.count || 0) + (m.frame ? m.frame.count : 0), 0);
  const swBad = Object.entries(result.pages).filter(([, m]) => m.W && (m.scrollWidthNoClip > m.W + 1 || (m.frame && m.frame.scrollWidthNoClip > m.frame.W + 1))).map(([k]) => k);
  result.summary = { overflowingElements: tot, pagesScrollWidthOver: swBad, pageErrors: errs };
  fs.writeFileSync(path.join(OUT, `${LABEL}.json`), JSON.stringify(result, null, 2));
  console.log(`總計超寬元素 ${tot}；拿掉 clip 後 scrollWidth 超寬頁面 ${swBad.length}：${swBad.join(', ')}；頁面錯誤 ${errs.length}`);
})().catch(e => { console.error(e); process.exitCode = 1; });
