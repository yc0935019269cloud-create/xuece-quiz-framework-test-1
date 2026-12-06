// 期末考點總整理（physopt-final）學習單元的逐步檢查。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/final-exam-qa/check.cjs [課id ...]
// 檢查（file:// 開 index.html，1280px 與 390px，獨立 context，先備份再還原 localStorage）：
//   - 單元 physopt-final 出現在生理光學課程列表、排在最前面（order 0.5）；
//   - 每一個文字課（非 launch）從第 1 步逐步走到最後一步：每步渲染成功（步數計數正確、內文不空白、沒有排版語法外露）、
//     沒有 console／頁面錯誤、沒有橫向捲動、表格不超出畫面寬度；check 題照答案作答後出現判定與解說；
//     example 能展開全部步驟與答案；practice 每題都在題庫裡、載得到並能作答；
//   - 每課第一步與含表格的步驟截圖（每課每寬度最多 6 張）：output/期末考點總整理/lesson-<課id>-<寬度>-<步驟序號>.png
// 結果：docs/期末考點總整理/qa.json（pass／fail／failed）。
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), url = require('url');
const ROOT = path.resolve(__dirname, '..', '..');
const UNIT = 'physopt-final';
const INDEX = url.pathToFileURL(path.join(ROOT, 'index.html')).href;
const SHOT = path.join(ROOT, 'output', '期末考點總整理');
const RESULT = path.join(ROOT, 'docs', '期末考點總整理', 'qa.json');
const ONLY = process.argv.slice(2).filter(a => !a.startsWith('--'));
const MAX_SHOTS = 6;
const LEAK = /\[\[img\]\]|^\s*:::|\{[obgrpy]:|\[!(big|tip|warn|why|key|note|exam)\]|==[^=\s]/m;
const checks = []; let pass = 0, fail = 0;
const ok = (name, cond, info) => { checks.push({ name, ok: !!cond, info: cond ? undefined : info }); cond ? pass++ : (fail++, console.log('FAIL', name, info === undefined ? '' : (typeof info === 'string' ? info : JSON.stringify(info)).slice(0, 400))); };

// 目前這一步的版面狀態
const layout = () => {
  const body = document.querySelector('#lpBody');
  const tables = [...document.querySelectorAll('#lpBody table')].map(t => { const r = t.getBoundingClientRect(); return { l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width) }; });
  const imgs = [...document.querySelectorAll('#lpBody img')].filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src'));
  return { cnt: (document.querySelector('#lpCnt') || {}).textContent || '', txt: body ? body.innerText : '', sw: document.documentElement.scrollWidth - innerWidth, vw: innerWidth, tables, badImg: imgs };
};

(async () => {
  fs.mkdirSync(SHOT, { recursive: true }); fs.mkdirSync(path.dirname(RESULT), { recursive: true });
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true });
  const summary = {};
  for (const [w, vp] of [['1280', { width: 1280, height: 900 }], ['390', { width: 390, height: 844 }]]) {
    const ctx = await b.newContext({ viewport: vp, hasTouch: w === '390', deviceScaleFactor: w === '390' ? 2 : 1 });
    const page = await ctx.newPage();
    let errs = [];
    page.on('pageerror', e => errs.push('pageerror ' + String(e)));
    // file:// 開啟時，彈珠模式會自動探測本機啟動器（localhost），連不上會出現 ERR_CONNECTION_REFUSED；這是環境探測，不算頁面錯誤
    page.on('console', m => { if (m.type() === 'error' && !/net::ERR_CONNECTION_REFUSED/.test(m.text())) errs.push('console ' + m.text()); });
    page.on('requestfailed', r => { const u = r.url(); if (/^file:/.test(u)) errs.push('requestfailed ' + u); });
    await page.goto(INDEX);
    await page.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel'));
    const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
    const key = await page.evaluate(() => SKEY('learn'));
    const reload = async () => { await page.reload(); await page.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel')); await page.evaluate(() => VOL.set('muted', true)); };
    try {
      // 乾淨的學習存檔、關掉戰鬥（只看教材本身）
      await page.evaluate(k => localStorage.setItem(k, JSON.stringify({ les: {}, rev: {}, cfg: { battle: false, open: {} }, last: null, stat: {} })), key);
      await reload();
      errs = [];
      // ---------- 課程列表：生理光學最前面 ----------
      const order = await page.evaluate(id => {
        App.go('learn', { tab: 'courses' });
        const heads = [...document.querySelectorAll('#learnBody h3.ltree-subj')], name = C.SUBJECTS.physopt.name;
        const h = heads.find(x => x.textContent.trim().startsWith(name));
        const cards = []; if (h) { let n = h.nextElementSibling; while (n && !(n.matches && n.matches('h3.ltree-subj'))) { n.querySelectorAll && n.querySelectorAll('.lpack').forEach(c => cards.push(c.dataset.pack)); if (n.matches && n.matches('.lpack')) cards.push(n.dataset.pack); n = n.nextElementSibling; } }
        const ps = LEARN_UI.packs.filter(p => p.subject === 'physopt');
        const me = ps.find(p => p.id === id);
        return { head: !!h, first: cards[0], n: cards.length, has: cards.includes(id), order: me && me.order, minOther: Math.min(...ps.filter(p => p.id !== id).map(p => p.order ?? 99)) };
      }, UNIT);
      ok(`${w} 課程列表：生理光學有「${UNIT}」`, order.head && order.has, order);
      ok(`${w} 課程列表：${UNIT} 排在生理光學最前面（order 0.5）`, order.first === UNIT && order.order === 0.5 && order.order < order.minOther, order);
      // ---------- 每一個文字課逐步走完 ----------
      const plan = await page.evaluate(id => { const p = LEARN_UI.packs.find(x => x.id === id); return p && p.lessons.map((l, li) => ({ li, id: l.id, launch: !!l.launch, steps: (l.steps || []).map(s => ({ type: s.type, kind: s.kind, answer: s.answer, nEx: (s.steps || []).length, hasAns: !!s.answer, explain: !!s.explain, qids: s.qids || [] })) })); }, UNIT);
      ok(`${w} 單元載入（${UNIT}）`, !!plan); if (!plan) throw new Error('找不到單元');
      for (const L of plan.filter(x => !x.launch && (!ONLY.length || ONLY.includes(x.id)))) {
        const N = L.steps.length, tagL = `${w} ${L.id}`;
        let shots = 0, nOk = 0;
        await page.evaluate(k => localStorage.setItem(k, JSON.stringify({ les: {}, rev: {}, cfg: { battle: false, open: {} }, last: null, stat: {} })), key);
        await reload(); errs = [];
        await page.evaluate(id => App.go('learn', { pack: id }), UNIT);
        await page.click(`[data-play="${L.li}"]`);
        const started = await page.waitForSelector('#lpBody', { timeout: 5000 }).then(() => true, () => false);
        ok(`${tagL} 開始播放`, started); if (!started) continue;
        for (let si = 0; si < N; si++) {
          const S = L.steps[si], tag = `${tagL} #${si + 1}(${S.type}${S.kind ? ':' + S.kind : ''})`;
          await page.waitForTimeout(S.type === 'card' ? 200 : 80);
          const e0 = errs.length;
          let lay = await page.evaluate(layout);
          ok(`${tag} 渲染：步數 ${si + 1} / ${N}、內文不空白、沒有語法外露、圖片載入`, lay.cnt.trim() === `${si + 1} / ${N}` && lay.txt.trim().length >= 5 && !LEAK.test(lay.txt) && !lay.badImg.length, { cnt: lay.cnt, len: lay.txt.trim().length, leak: (lay.txt.match(LEAK) || [])[0], badImg: lay.badImg });
          // ---- 互動 ----
          if (S.type === 'check') {
            const r = await page.evaluate(S => {
              const box = document.querySelector('#lpBody .lc'); if (!box) return { err: '沒有 .lc' };
              if (S.kind === 'single' || S.kind === 'tf') {
                const ix = a => typeof a === 'number' ? a : String(a).charCodeAt(0) - 65;   // 建置後答案是索引（0 起算）
                const i = S.kind === 'tf' ? (S.answer ? 0 : 1) : ix(S.answer);
                const btn = box.querySelectorAll('.lc-opt')[i]; if (!btn) return { err: '找不到選項 ' + S.answer }; btn.click();
              } else if (S.kind === 'multi') {
                const btns = box.querySelectorAll('.lc-opt'), ix = a => typeof a === 'number' ? a : String(a).charCodeAt(0) - 65; S.answer.forEach(a => btns[ix(a)] && btns[ix(a)].click()); box.querySelector('.lc-confirm').click();
              } else if (S.kind === 'fill') {
                const inp = box.querySelector('.lc-in'); inp.value = S.answer[0]; box.querySelector('.lc-ans button').click();
              } else return { err: '未支援的題型 ' + S.kind };
              return null;
            }, S);
            await page.waitForTimeout(150);
            const fb = await page.evaluate(() => { const v = document.querySelector('#lpBody .lc-fb .verdict'); return { verdict: v ? v.textContent : '', green: !!(v && v.classList.contains('green-t')), ex: (document.querySelector('#lpBody .lc-fb .lc-ex') || {}).innerText || '' }; });
            ok(`${tag} 照答案作答 → 判定答對、出現解說`, !r && fb.green && (!S.explain || fb.ex.trim().length >= 5) && S.explain, { r, fb, hasExplain: S.explain });
          } else if (S.type === 'example') {
            const r = await page.evaluate(() => { const ab = document.querySelector('#exAll'); if (!ab) return { err: '沒有全部展開' }; ab.click(); return { steps: document.querySelectorAll('#lpBody .lp-step').length, ans: !!document.querySelector('#lpBody .lp-exans'), btn: !!document.querySelector('#exNext') }; });
            ok(`${tag} 範例全部展開：${S.nEx} 步＋答案`, !r.err && r.steps === S.nEx && S.nEx >= 1 && (!S.hasAns || r.ans) && !r.btn, r);
          } else if (S.type === 'practice') {
            const miss = await page.evaluate(q => q.filter(x => !Store.Q[x]), S.qids);
            ok(`${tag} 實戰題號都在題庫裡（${S.qids.length} 題）`, S.qids.length >= 1 && !miss.length, miss);
            for (let k = 0; k < 20; k++) {
              const it = await page.evaluate(() => { const box = document.querySelector('#lpBody .lp-q'), tg = [...document.querySelectorAll('#lpBody .tag')].map(t => t.textContent).find(t => /第 \d+ \/ \d+ 題/.test(t)) || ''; return { has: !!box, len: box ? box.innerText.trim().length : 0, opts: box ? box.querySelectorAll('.opt').length : 0, tag: tg }; });
              ok(`${tag} 實戰${it.tag || '題目'} 載得到`, it.has && it.len >= 5, it);
              if (!it.has) break;
              const ans = await page.evaluate(() => {
                // 只驗證題目能作答（不論對錯）；作答紀錄在結束時隨 localStorage 一起還原
                const box = document.querySelector('#lpBody .lp-q');
                const opts = box.querySelectorAll('.opt');
                if (opts.length) { opts[0].click(); const cf = box.querySelector('.confirm'); if (cf) cf.click(); return 'opt'; }
                const inp = box.querySelector('input.fill-in, input.px-in'); if (inp) { inp.value = '0'; inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); const bt = box.querySelector('button.gold'); bt && bt.click(); return 'fill'; }
                return 'none';
              });
              await page.waitForTimeout(150);
              const nx = await page.evaluate(() => { const n = document.querySelector('#lpNext'); return { dis: n.disabled, t: n.textContent }; });
              ok(`${tag} 實戰${it.tag} 作答後可以繼續`, ans !== 'none' && !nx.dis, { ans, nx });
              if (nx.dis || !/下一題/.test(nx.t)) break;
              await page.click('#lpNext'); await page.waitForTimeout(120);
            }
          }
          // ---- 版面（互動後內容最完整時再量一次）----
          lay = await page.evaluate(layout);
          const wideT = lay.tables.filter(t => t.l < -1 || t.r > lay.vw + 1);
          ok(`${tag} 沒有橫向捲動`, lay.sw <= 1, lay.sw);
          if (lay.tables.length) ok(`${tag} 表格不超出畫面寬度（${lay.tables.length} 個）`, !wideT.length, { vw: lay.vw, wideT });
          if ((si === 0 || lay.tables.length) && shots < MAX_SHOTS) {
            await page.evaluate(() => { const b = document.querySelector('#lpBody'); b && b.scrollIntoView({ block: 'start', behavior: 'instant' }); });
            await page.screenshot({ path: path.join(SHOT, `lesson-${L.id}-${w}-${si + 1}.png`), fullPage: false });
            shots++;
          }
          const stepErrs = errs.slice(e0);
          ok(`${tag} 沒有 console／頁面錯誤`, !stepErrs.length, stepErrs.slice(0, 3).join(' ; '));
          nOk++;
          // ---- 下一步 ----
          if (si < N - 1) {
            const en = await page.waitForFunction(() => { const n = document.querySelector('#lpNext'); return n && !n.disabled; }, null, { timeout: 4000 }).then(() => true, () => false);
            ok(`${tag} 「繼續」可以按`, en);
            if (!en) break;
            await page.click('#lpNext');
            await page.waitForFunction(c => (document.querySelector('#lpCnt') || {}).textContent !== c, lay.cnt, { timeout: 4000 }).catch(() => { });
          } else {
            const fin = await page.evaluate(() => { const n = document.querySelector('#lpNext'); return n && !n.disabled && /完成本課/.test(n.textContent); });
            ok(`${tag} 最後一步「完成本課」可以按`, fin);
          }
        }
        summary[tagL] = { steps: N, walked: nOk, shots };
      }
    } catch (e) { ok(`${w} 測試流程例外`, false, String(e && e.stack || e).slice(0, 600)); }
    finally {
      await page.evaluate(bk => { localStorage.clear(); Object.entries(bk).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup).catch(() => { });
    }
    await ctx.close();
  }
  await b.close();
  const out = { date: new Date().toISOString(), unit: UNIT, lessons: ONLY.length ? ONLY : 'all', pass, fail, summary, failed: checks.filter(c => !c.ok), checks };
  fs.writeFileSync(ONLY.length ? RESULT.replace(/qa\.json$/, `qa-partial-${ONLY.join('-')}.json`) : RESULT, JSON.stringify(out, null, 1));
  console.log(JSON.stringify({ pass, fail, summary }, null, 1));
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
