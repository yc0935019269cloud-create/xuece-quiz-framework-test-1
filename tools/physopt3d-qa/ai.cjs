// 3D 動畫頁「💬 問 AI」的檢查（v211）。
// 執行：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/physopt3d-qa/ai.cjs
// 檢查（1280px／390px）：u6～u12 與期末考點總整理 final-a～d 都有入口且不蓋到 3D 舞台、單獨開啟時顯示說明；App 內按入口 → AI 助教疊在外框上、
// 未登入顯示原本的登入提示、問題框預填快捷問句、pageCtx 帶到目前這一格與拉桿數值與截圖、調拉桿／換格會更新；
// 模擬登入後送出：攔截 ai-chat 請求（不呼叫真的 AI），確認送出的內容含當格文字、最新數值與截圖。
// 結果與證據：output/physopt3d-ai/（qa.json、pagectx-*.json、*.png）。獨立 context，備份並還原 localStorage。
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), url = require('url');
const ROOT = path.resolve(__dirname, '..', '..');
const OUT = path.join(ROOT, 'output', 'physopt3d-ai');
const PAGES = ['u6', 'u7', 'u8', 'u9', 'u10', 'u11', 'u12', 'final-a', 'final-b', 'final-c', 'final-d'];
const fileURL = rel => url.pathToFileURL(path.join(ROOT, rel)).href;
const checks = []; let pass = 0, fail = 0;
const ok = (name, cond, info) => { checks.push({ name, ok: !!cond, info: cond ? undefined : info }); cond ? pass++ : (fail++, console.log('FAIL', name, info || '')); };
const QUICK0 = '這一格在講什麼？';

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const [mode, vp] of [['1280', { width: 1280, height: 800 }], ['390', { width: 390, height: 844 }]]) {
    const ctx = await b.newContext({ viewport: vp, hasTouch: mode === '390', deviceScaleFactor: mode === '390' ? 2 : 1 });
    // 任何對外連線都擋掉；ai-chat／ai_status 由下面的模擬回應
    const sent = [];
    await ctx.route(/^https?:\/\//, async r => {
      const u = r.request().url();
      if (/\/rpc\/ai_status/.test(u)) return r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ allowed: true, limit: null, used: 0, email: 'qa@example.com' }) });
      if (/\/functions\/v1\/ai-chat/.test(u)) { sent.push(JSON.parse(r.request().postData() || '{}')); return r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ text: '（測試用假回答）', provider: 'qa', model: 'qa', used: 1 }) }); }
      return r.abort();
    });

    // ---------- 單獨開啟的 3D 頁 ----------
    for (const pg of PAGES) {
      const tag = `${pg} ${mode} 單獨開啟`, errs = [];
      const page = await ctx.newPage();
      page.on('pageerror', e => errs.push('pageerror ' + String(e)));
      page.on('console', m => { if (m.type() === 'error') errs.push('console ' + m.text()); });
      await page.goto(fileURL(`lab/physopt/${pg}.html`));
      await page.waitForFunction(() => window.LAB && LAB.ready, null, { timeout: 15000 });
      await page.waitForTimeout(300);
      const g = await page.evaluate(() => {
        const a = document.getElementById('askai'), r = a.getBoundingClientRect(), top = document.querySelector('.top').getBoundingClientRect();
        // 捲到每一格的舞台置中，確認入口沒有蓋到舞台
        const over = [...document.querySelectorAll('.stage')].map(st => { st.scrollIntoView({ block: 'center', behavior: 'instant' }); const s = st.getBoundingClientRect(), q = a.getBoundingClientRect(); return !(q.right <= s.left || q.left >= s.right || q.bottom <= s.top || q.top >= s.bottom); });
        scrollTo(0, 0);
        return { text: a.textContent, w: r.width, h: r.height, inTop: r.top >= top.top - 1 && r.bottom <= top.bottom + 1, right: r.right, vw: innerWidth, over: over.filter(Boolean).length, n: over.length, hs: document.documentElement.scrollWidth <= innerWidth + 1, back: document.getElementById('back').getBoundingClientRect().width, h1: document.querySelector('.top h1').getBoundingClientRect().width };
      });
      ok(`${tag} 有「💬 問 AI」入口、在頂部列內、夠大好按`, /問 AI/.test(g.text) && g.inTop && g.h >= 40 && g.w >= 60 && g.right <= g.vw, JSON.stringify(g));
      ok(`${tag} 入口不蓋到任何一格的 3D 舞台（${g.n} 格）`, g.over === 0 && g.n >= 3, JSON.stringify(g));
      ok(`${tag} 沒有橫向捲動、標題仍看得到`, g.hs && g.h1 >= 60, JSON.stringify(g));
      await page.click('#askai');
      const tip = await page.evaluate(() => { const t = document.querySelector('.aitip'); return t ? t.textContent : ''; });
      ok(`${tag} 單獨開啟時按入口顯示說明`, /刷題地牢/.test(tip), tip);
      const c = await page.evaluate(() => LAB.aiCtx());
      ok(`${tag} LAB.aiCtx 有單元、格、公式、控制、結果、截圖`, c && /單元/.test(c.unit) && c.idx === 1 && c.title && c.take && c.formula.length && c.controls.length && c.controls.every(x => x.name && x.value !== '') && c.results.length && /^data:image\/jpeg;base64,/.test(c.shot), JSON.stringify(c && { ...c, shot: (c.shot || '').slice(0, 30) }).slice(0, 600));
      if (pg === 'u8') await page.screenshot({ path: path.join(OUT, `standalone-u8-${mode}.png`) });
      ok(`${tag} 沒有錯誤`, !errs.length, errs.slice(0, 3).join(' | '));
      await page.close();
    }

    // ---------- App 內（launch 課外框） ----------
    const page = await ctx.newPage(), errs = [];
    page.on('pageerror', e => errs.push('pageerror ' + String(e)));
    page.on('console', m => { if (m.type() === 'error' && !/ERR_FAILED|net::/.test(m.text())) errs.push('console ' + m.text()); });
    await page.goto(fileURL('index.html'));
    await page.waitForFunction(() => typeof App !== 'undefined' && document.querySelector('#screen .panel'));
    const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
    try {
      await page.evaluate(() => VOL.set('muted', true));
      const tag = `app ${mode}`;
      const open = async (pg, unit) => {
        await page.evaluate(id => App.go('learn', { pack: id }), unit);
        const labURL = fileURL(`lab/physopt/${pg}.html`);
        // launch 課不一定是第一課（physopt-final 有 4 個 launch 課），依 launch 路徑找它在列表的位置
        const li = await page.evaluate(({ id, f }) => LEARN_UI.packs.find(p => p.id === id).lessons.findIndex(l => l.launch === f), { id: unit, f: `lab/physopt/${pg}.html` });
        const [frame] = await Promise.all([
          page.waitForEvent('framenavigated', {
            predicate: frame => frame.parentFrame() === page.mainFrame() && frame.url() === labURL,
            timeout: 15000,
          }),
          page.click(`[data-play="${li}"]`),
        ]);
        await frame.waitForFunction(() => window.LAB && LAB.ready, null, { timeout: 15000 });
        await frame.waitForTimeout(500);
        return frame;
      };
      let frame = await open('u8', 'physopt-u8-refraction');
      ok(`${tag} 開啟外框時還沒有 lab 當頁內容`, await page.evaluate(() => { const p = LEARN_UI.pageCtx(); return !p || !p.lab; }));
      // 捲到第 2 格、把度數 U 調成 −5.50 D，再按入口
      await frame.evaluate(() => { document.querySelector('section[data-scene="s2"] .stage').scrollIntoView({ block: 'center', behavior: 'instant' }); LAB.goto('s2'); LAB.set('s2', { U: -5.5 }); });
      await frame.waitForTimeout(500);
      await page.screenshot({ path: path.join(OUT, `app-u8-entry-${mode}.png`) });
      const ent = await frame.evaluate(() => { const a = document.getElementById('askai').getBoundingClientRect(), s = document.querySelector('section[data-scene="s2"] .stage').getBoundingClientRect(); return { vis: a.width > 0 && a.top >= 0 && a.bottom <= innerHeight, over: !(a.right <= s.left || a.left >= s.right || a.bottom <= s.top || a.top >= s.bottom), stageVis: s.top >= 0 && s.bottom <= innerHeight + 1 }; });
      ok(`${tag} 外框內入口可見、不擋 3D 舞台`, ent.vis && !ent.over, JSON.stringify(ent));
      await frame.click('#askai');
      await page.waitForFunction(() => { const p = document.getElementById('aiPanel'); return p && !p.hidden; }, null, { timeout: 5000 });
      await page.waitForTimeout(400);
      const st = await page.evaluate(() => {
        const p = document.getElementById('aiPanel'), r = p.getBoundingClientRect(), top = document.elementFromPoint(r.left + r.width / 2, r.top + 20);
        return { onTop: p.contains(top), launch: !!document.querySelector('.launch-ov'), cls: document.documentElement.classList.contains('launch-on'), status: p.querySelector('.aip-st').textContent, loginBtn: !!p.querySelector('[data-ai="login"]'), val: p.querySelector('textarea').value, quick: [...p.querySelectorAll('[data-act="quick"]')].map(x => x.textContent), pageLine: p.querySelector('.aip-page').textContent, pageHidden: p.querySelector('.aip-page').hidden, inView: r.left >= -1 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1 };
      });
      ok(`${tag} AI 助教開啟並疊在外框上面`, st.onTop && st.launch && st.cls && st.inView, JSON.stringify(st));
      ok(`${tag} 未登入：顯示原本的登入提示與登入按鈕`, /登入後就能使用/.test(st.status) && st.loginBtn, st.status);
      ok(`${tag} 問題框預填「${QUICK0}」＋4 個快捷問句`, st.val === QUICK0 && st.quick.length === 4 && st.quick[0] === QUICK0, JSON.stringify({ v: st.val, q: st.quick }));
      ok(`${tag} 面板顯示會附本頁文字與 1 張圖`, !st.pageHidden && /第 2 格/.test(st.pageLine) && /與 1 張圖/.test(st.pageLine), st.pageLine);
      await page.screenshot({ path: path.join(OUT, `app-u8-ai-login-${mode}.png`) });
      const dump = async name => {
        const p = await page.evaluate(() => { const p = LEARN_UI.pageCtx(); return p && { lab: p.lab, label: p.label, subj: p.subj, text: p.text, query: p.query, quick: p.quick, images: p.images.map(i => ({ label: i.label, bytes: i.src.length, head: i.src.slice(0, 40), src: i.src })) }; });
        if (p && p.images[0]) { fs.writeFileSync(path.join(OUT, `${name}-${mode}.jpg`), Buffer.from(p.images[0].src.split(',')[1], 'base64')); p.images.forEach(i => delete i.src); }
        fs.writeFileSync(path.join(OUT, `${name}-${mode}.json`), JSON.stringify(p, null, 2));
        return p;
      };
      const c1 = await dump('pagectx-u8-s2');
      ok(`${tag} pageCtx：單元、目前第 2 格標題、一句話、公式`, c1 && c1.lab && /單元：/.test(c1.text) && /第 2 \/ \d+ 格「對不準只有兩種/.test(c1.text) && /一句話重點：/.test(c1.text) && /這一格的公式：/.test(c1.text) && c1.subj === 'physopt', c1 && c1.text.slice(0, 400));
      ok(`${tag} pageCtx：拉桿目前數值（度數 U = −5.50 D）與算出的結果`, c1 && /度數 U = −5\.50 D/.test(c1.text) && /依目前數值算出的結果/.test(c1.text) && /屈光力 P = \S+ D/.test(c1.text) && /選項 kind = 軸性/.test(c1.text), c1 && c1.text);
      // 截圖不是空白
      const img = await page.evaluate(() => new Promise(res => { const p = LEARN_UI.pageCtx(), im = new Image(); im.onload = () => { const k = document.createElement('canvas'); k.width = 160; k.height = 90; const x = k.getContext('2d'); x.drawImage(im, 0, 0, 160, 90); const d = x.getImageData(0, 0, 160, 90).data, set = new Set(); let lit = 0; for (let i = 0; i < d.length; i += 4) { set.add((d[i] >> 3) << 10 | (d[i + 1] >> 3) << 5 | (d[i + 2] >> 3)); if (d[i] + d[i + 1] + d[i + 2] > 120) lit++; } res({ w: im.naturalWidth, h: im.naturalHeight, colors: set.size, lit }); }; im.onerror = () => res({ w: 0 }); im.src = p.images[0] ? p.images[0].src : ''; }));
      ok(`${tag} pageCtx：附 3D 畫布截圖（JPEG、非空白）`, c1 && c1.images.length === 1 && /^data:image\/jpeg;base64,/.test(c1.images[0].head) && img.w >= 300 && img.w <= 1280 && img.colors >= 4 && img.lit >= 40, JSON.stringify(img));
      // 調拉桿 → 自動更新
      await frame.evaluate(() => LAB.set('s2', { U: 2.25, kind: 'refr' }));
      await page.waitForTimeout(900);
      const c2 = await page.evaluate(() => LEARN_UI.pageCtx().text);
      ok(`${tag} 調拉桿與選項後 pageCtx 自動更新`, /度數 U = \+2\.25 D/.test(c2) && /選項 kind = 屈光性/.test(c2), c2);
      // 換到第 3 格 → 自動更新
      await frame.evaluate(() => { document.querySelector('section[data-scene="s3"] .stage').scrollIntoView({ block: 'center', behavior: 'instant' }); LAB.goto('s3'); });
      await page.waitForTimeout(1000);
      const c3 = await page.evaluate(() => ({ t: LEARN_UI.pageCtx().text, line: document.querySelector('#aiPanel .aip-page').textContent }));
      ok(`${tag} 捲到第 3 格後 pageCtx 與面板標示跟著換`, /第 3 \/ \d+ 格/.test(c3.t) && /第 3 格/.test(c3.line), c3.t.slice(0, 300));
      // 小步驟（v214）：第 3 格拆成 2 步，一開始在第 1 步；按「下一步」後 pageCtx 跟著換，只列這一步看得到的拉桿
      ok(`${tag} 小步驟：pageCtx 帶到第 1 / 2 步，沒顯示的拉桿不列`, /小步驟，學生目前在第 1 \/ 2 步「/.test(c3.t) && !/頂點距離/.test((c3.t.match(/拉桿／選項目前的數值[\s\S]*?依目前數值/) || [''])[0]) && /第 1\/2 步/.test(c3.line), c3.t.slice(0, 900) + ' | ' + c3.line);
      await frame.evaluate(() => document.querySelector('section[data-scene="s3"] .stepbar [data-go="next"]').click());   // AI 面板疊在外框上，直接在頁內觸發
      await page.waitForTimeout(1000);
      const c3b = await page.evaluate(() => { const p = LEARN_UI.pageCtx(); return { t: p.text, label: p.label, n: p.images.length }; });
      ok(`${tag} 小步驟：按「下一步」後 pageCtx 換成第 2 / 2 步並附截圖`, /小步驟，學生目前在第 2 \/ 2 步「/.test(c3b.t) && /最後一步/.test(c3b.t) && /第 2\/2 步/.test(c3b.label) && c3b.n === 1, c3b.t.slice(0, 900));
      fs.mkdirSync(path.join(ROOT, 'output', 'physopt3d-steps'), { recursive: true });
      fs.writeFileSync(path.join(ROOT, 'output', 'physopt3d-steps', `pagectx-u8-s3-step2-${mode}.txt`), c3b.t);
      // 登入按鈕 → 雲端同步視窗疊在外框上；Esc 只關視窗
      await page.click('#aiPanel [data-ai="login"]');
      await page.waitForSelector('.modal-bg');
      const md = await page.evaluate(() => { const m = document.querySelector('.modal-bg .modal, .modal-bg > *'), r = m.getBoundingClientRect(); return { onTop: m.contains(document.elementFromPoint(r.left + r.width / 2, r.top + 12)) || document.querySelector('.modal-bg').contains(document.elementFromPoint(r.left + r.width / 2, r.top + 12)), text: document.querySelector('.modal-bg').textContent.slice(0, 40) }; });
      ok(`${tag} 按「登入」→ 雲端同步視窗疊在外框上`, md.onTop && /雲端同步/.test(md.text), JSON.stringify(md));
      await page.screenshot({ path: path.join(OUT, `app-u8-login-modal-${mode}.png`) });
      await page.evaluate(() => U.clearModals && U.clearModals());
      await page.waitForTimeout(200);
      ok(`${tag} 關掉登入視窗後外框與 AI 助教還在`, await page.evaluate(() => !document.querySelector('.modal-bg') && !!document.querySelector('.launch-ov') && !document.getElementById('aiPanel').hidden));

      // ---------- 模擬已登入：送出（請求被攔截，不呼叫真的 AI） ----------
      await page.evaluate(() => { Object.defineProperty(CLOUD, 'signedIn', { get: () => true, configurable: true }); Object.defineProperty(CLOUD, 'email', { get: () => 'qa@example.com', configurable: true }); CLOUD.token = async () => 'qa-token'; });
      await frame.evaluate(() => { document.querySelector('section[data-scene="s2"] .stage').scrollIntoView({ block: 'center', behavior: 'instant' }); LAB.goto('s2'); });
      await page.waitForTimeout(900);
      // 送出前一刻才改拉桿：refresh() 應該拿到最新值
      await frame.evaluate(() => LAB.set('s2', { U: -7.75, kind: 'axial' }));
      sent.length = 0;
      await page.evaluate(() => { const p = document.getElementById('aiPanel'); p.querySelector('[data-act="quick"]').click(); });
      await page.waitForFunction(() => { const l = document.querySelector('#aiPanel .aip-list'); return l && /測試用假回答/.test(l.textContent); }, null, { timeout: 8000 }).catch(() => { });
      const body = sent[0], last = body && body.messages[body.messages.length - 1], parts = last && Array.isArray(last.content) ? last.content : null;
      const textPart = parts ? parts.find(x => x.type === 'text').text : (last ? String(last.content) : '');
      ok(`${tag} 送出的請求只有 1 筆、含【目前的學習頁面】與這一格`, sent.length === 1 && /【目前的學習頁面】/.test(textPart) && /第 2 \/ \d+ 格「對不準只有兩種/.test(textPart) && new RegExp('【問題】\\n' + QUICK0.replace('？', '\\？')).test(textPart), textPart.slice(0, 300));
      ok(`${tag} 送出的是送出前一刻的拉桿數值（−7.75 D）`, /度數 U = −7\.75 D/.test(textPart) && /選項 kind = 軸性/.test(textPart), (textPart.match(/拉桿[\s\S]{0,200}/) || [''])[0]);
      ok(`${tag} 送出的請求附 1 張截圖`, parts && parts.filter(x => x.type === 'image_url').length === 1 && /^data:image\/jpeg;base64,/.test(parts.find(x => x.type === 'image_url').image_url.url) && /【本次附圖】\n圖 1：3D 動畫目前的畫面/.test(textPart));
      ok(`${tag} 請求裡沒有金鑰以外的多餘欄位（system＋messages）`, body && Object.keys(body).sort().join() === 'messages,system');
      if (body) fs.writeFileSync(path.join(OUT, `request-u8-s2-${mode}.json`), JSON.stringify({ note: '攔截到的 ai-chat 請求（模擬登入，未呼叫真的 AI）；圖片只留長度', system_chars: body.system.length, messages: body.messages.map(m => ({ role: m.role, content: Array.isArray(m.content) ? m.content.map(x => x.type === 'text' ? x : { type: x.type, bytes: x.image_url.url.length, head: x.image_url.url.slice(0, 30) }) : m.content })) }, null, 2));
      await page.screenshot({ path: path.join(OUT, `app-u8-ai-answer-${mode}.png`) });

      // Esc：在 AI 助教裡按只關助教；關外框後當頁內容清掉
      await page.focus('#aiPanel textarea'); await page.keyboard.press('Escape'); await page.waitForTimeout(200);
      ok(`${tag} 在 AI 助教裡按 Esc 只關助教、外框還在`, await page.evaluate(() => document.getElementById('aiPanel').hidden && !!document.querySelector('.launch-ov')));
      await page.click('.launch-x'); await page.waitForTimeout(300);
      ok(`${tag} 關掉外框後 pageCtx 不再是 3D 頁、launch-on 移除`, await page.evaluate(() => { const p = LEARN_UI.pageCtx(); return (!p || !p.lab) && !document.querySelector('.launch-ov') && !document.documentElement.classList.contains('launch-on'); }));

      // 其他頁（u6～u12 其餘 6 頁＋final-a～d）：外框內按入口都能帶到當格與控制數值
      for (const pg of PAGES.filter(x => x !== 'u8')) {
        const unit = await page.evaluate(f => LEARN_UI.packs.find(p => p.lessons.some(l => l.launch === f)).id, `lab/physopt/${pg}.html`);
        await page.evaluate(() => AI.toggle(false));
        frame = await open(pg, unit);
        await frame.click('#askai');
        await page.waitForFunction(() => { const p = document.getElementById('aiPanel'); return p && !p.hidden && LEARN_UI.pageCtx() && LEARN_UI.pageCtx().lab; }, null, { timeout: 5000 }).catch(() => { });
        const c = await page.evaluate(() => { const p = LEARN_UI.pageCtx(); return p && { lab: p.lab, text: p.text, n: p.images.length }; });
        ok(`${tag} ${pg} 外框內按入口 → pageCtx 有當格、數值、結果、截圖`, c && c.lab && /第 1 \/ \d+ 格「/.test(c.text) && /拉桿／選項目前的數值/.test(c.text) && /依目前數值算出的結果/.test(c.text) && c.n === 1, c && c.text.slice(0, 500));
        if (c) fs.writeFileSync(path.join(OUT, `pagectx-${pg}-s1-${mode}.txt`), c.text);
        // 小步驟：這一頁第一個有拆步的格子，換到第 2 步 → pageCtx 帶到那一步
        const sid = await frame.evaluate(() => { const s = [...document.querySelectorAll('section.idea[data-scene]')].find(x => LAB.steps(x.dataset.scene) > 1); if (!s) return null; s.querySelector('.stage').scrollIntoView({ block: 'center', behavior: 'instant' }); LAB.goto(s.dataset.scene); LAB.step(s.dataset.scene, 2); return { id: s.dataset.scene, n: LAB.steps(s.dataset.scene), say: s.querySelector('.stepsay').textContent.trim() }; });
        if (sid) {
          await page.waitForTimeout(1000);
          const cs = await page.evaluate(() => { const p = LEARN_UI.pageCtx(); return p && { text: p.text, n: p.images.length }; });
          ok(`${tag} ${pg} ${sid.id} 小步驟：pageCtx 帶到第 2 / ${sid.n} 步與這一步的說明`, cs && new RegExp(`小步驟，學生目前在第 2 / ${sid.n} 步「`).test(cs.text) && cs.text.includes(sid.say.slice(0, 12)) && cs.n === 1, cs && cs.text.slice(0, 700));
          if (cs) fs.writeFileSync(path.join(ROOT, 'output', 'physopt3d-steps', `pagectx-${pg}-${sid.id}-step2-${mode}.txt`), cs.text);
        } else ok(`${tag} ${pg} 沒有拆步的格子（只有 u6 應該如此）`, pg === 'u6');
        if (pg === 'u6') await page.screenshot({ path: path.join(OUT, `app-u6-ai-${mode}.png`) });
        await page.click('.launch-x'); await page.waitForTimeout(200);
      }
      // 一般課程的 pageCtx 不受影響
      await page.evaluate(() => AI.toggle(false));
      const normal = await page.evaluate(() => { App.go('learn', { pack: 'physopt-u8-refraction' }); const b = document.querySelector('[data-play="1"]'); b.click(); const p = LEARN_UI.pageCtx(); return p && { lab: !!p.lab, t: p.text.slice(0, 60), refresh: !!p.refresh }; });
      ok(`${tag} 一般課程的 pageCtx 照舊（不是 3D 頁、沒有 refresh）`, normal && !normal.lab && !normal.refresh && /【目前的學習頁面】/.test(normal.t), JSON.stringify(normal));
      ok(`${tag} 沒有頁面錯誤`, !errs.length, errs.slice(0, 4).join(' | '));
    } catch (e) { ok(`app ${mode} 測試流程例外`, false, String(e && e.stack || e).slice(0, 600)); }
    finally {
      await page.evaluate(bk => { localStorage.clear(); Object.entries(bk).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup).catch(() => { });
    }
    await ctx.close();
  }
  await b.close();
  fs.writeFileSync(path.join(OUT, 'qa.json'), JSON.stringify({ at: new Date().toISOString(), pass, fail, checks }, null, 2));
  console.log(`physopt3d-ai QA: ${pass} pass / ${fail} fail`);
  process.exit(fail ? 1 : 0);
})();
