// 第二批新圖遊戲內截圖＋動畫檢查：headless Edge、file://、獨立 context，備份並還原 localStorage。
// 用法：$env:NODE_PATH='E:\NEWTEST\skull-atlas-3d\node_modules'; node tools/shop-art/shots.cjs
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), url = require('url');
const ROOT = path.resolve(__dirname, '../..'), OUT = path.join(ROOT, '.workers/shop-art/shots');
fs.mkdirSync(OUT, { recursive: true });
const results = []; const ok = (name, cond, extra) => { results.push({ name, pass: !!cond, extra }); console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : ' ' + JSON.stringify(extra))); };
const NEW_ITEMS = ['cabin_spinningwheel', 'cabin_cuckooclock', 'forest_acornbasket', 'acad_abacus', 'sea_driftwoodmobile', 'jp_washbasin', 'arc_phoenixcage', 'arc_orrery'];
const NEW_SCENES = ['scene_terraces', 'scene_mangrove', 'scene_canyon', 'scene_mill', 'scene_greenhouse', 'scene_reedlake', 'scene_aurora', 'scene_sunpalace'];
const NEW_PETS = ['quokka', 'capybara', 'axolotl', 'hedgehog', 'red_panda', 'penguin', 'jade_kirin', 'solar_phoenix'];

(async () => {
  const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true });
  const errors = [];
  for (const width of [1100, 390]) {
    const tag = `[${width}]`, sfx = width === 390 ? '-390' : '';
    const ctx = await browser.newContext({ viewport: { width, height: 900 }, hasTouch: width === 390 });
    const page = await ctx.newPage();
    page.on('pageerror', e => errors.push(tag + ' ' + String(e)));
    page.on('console', m => { if (m.type() === 'error') errors.push(tag + ' console: ' + m.text()); });
    await page.goto(url.pathToFileURL(path.join(ROOT, 'index.html')).href);
    await page.waitForFunction(() => typeof Screens !== 'undefined' && typeof DECOR !== 'undefined' && typeof Store !== 'undefined');
    const backup = await page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
    const clear = () => page.evaluate(() => { if (U.clearModals) U.clearModals(); document.querySelectorAll('#modalRoot > *').forEach(e => e.remove()); });
    try {
      await page.evaluate(() => { const p = Store.profile; p.gems = 9000; p.starterPicked = true; p.newsSeen = ['*']; Store.saveProfile(); });
      // ---- 資料註冊 ----
      const reg = await page.evaluate(([I, S, P]) => ({
        items: I.filter(id => DECOR.data().byId[id]).length, scenes: S.filter(id => DECOR.data().sceneById[id]).length, pets: P.filter(id => C.pet(id)).length,
        itemPool: I.map(id => Object.keys(DECOR.POOLS).filter(k => DECOR.rates(k).counts && DECOR.data().byId[id] && DECOR.POOLS[k].series.includes(DECOR.data().byId[id].series))[0]),
        scenePrice: S.map(id => DECOR.price(id)), petCost: P.map(id => C.pet(id).cost),
        arcaneSSR: DECOR.rates('arcane').ssr.map(x => x.id + ' ' + x.pct.toFixed(2) + '%')
      }), [NEW_ITEMS, NEW_SCENES, NEW_PETS]);
      ok(`${tag} 三區各註冊 8：物件 ${reg.items}、場景 ${reg.scenes}、寵物 ${reg.pets}`, reg.items === 8 && reg.scenes === 8 && reg.pets === 8, reg);
      ok(`${tag} 物件都在卡池、場景都有取得方式`, reg.itemPool.every(Boolean) && reg.scenePrice.every(n => n > 0), reg);
      fs.writeFileSync(path.join(OUT, 'registry.json'), JSON.stringify(reg, null, 1));

      // ---- 背景商店：場景分頁 ----
      await page.evaluate(S => { const d = DECOR.ensure(); ['scene_aurora', 'scene_sunpalace', 'scene_mill'].forEach(id => { if (!d.scenes.includes(id)) d.scenes.push(id); }); Store.saveProfile(); App.go('decor'); DECOR.screen('scenes'); }, NEW_SCENES);
      await clear();
      await page.waitForSelector('.dc-scene-card');
      const sceneImgs = await page.evaluate(S => Promise.all(S.map(id => new Promise(res => { const s = DECOR.data().sceneById[id], im = new Image(); im.onload = () => res(im.naturalWidth === 1536); im.onerror = () => res(false); im.src = s.file; }))), NEW_SCENES);
      ok(`${tag} 8 個新場景圖可載入（1536 寬）`, sceneImgs.every(Boolean), sceneImgs);
      const fxCount = await page.evaluate(() => [...document.querySelectorAll('.dc-scene-th .scene-fx')].length);
      ok(`${tag} 商店場景縮圖有特效層`, fxCount >= 8, fxCount);
      const first = page.locator('.dc-scene-card').nth(15);
      await first.scrollIntoViewIfNeeded(); await page.waitForTimeout(1200);
      await page.screenshot({ path: path.join(OUT, `shop-scenes${sfx}.png`) });

      // ---- 抽獎：十連（固定亂數，含新 SR／SSR） ----
      await page.evaluate(() => { const q = [0.995, 0.3, 0.93, 0.9, 0.3, 0.1, 0.7, 0.5, 0.995, 0.3, 0.93, 0.9, 0.5, 0.5, 0.7, 0.2, 0.3, 0.9, 0.7, 0.9]; DECOR._rng = () => q.length ? q.shift() : 0.5; DECOR.screen('gacha'); });
      await page.click('.dc-pool[data-pool="arcane"]');
      await page.click('#dcP10');
      await page.waitForSelector('.dc-reveal .dc-card');
      await page.waitForTimeout(2600);
      const rev = await page.evaluate(() => [...document.querySelectorAll('.dc-reveal .dc-card')].map(c => ({ r: [...c.classList].find(x => x.startsWith('r-')), name: c.querySelector('b').textContent,
        before: getComputedStyle(c, '::before').animationName, after: getComputedStyle(c, '::after').animationName, float: getComputedStyle(c.querySelector('.dc-card-img .dc-img') || c).animationName })));
      ok(`${tag} 十連含新 SSR 金環行星儀與新 SR 焰羽琉璃龕`, rev.some(x => x.name === '金環行星儀' && x.r === 'r-SSR') && rev.some(x => x.name === '焰羽琉璃龕' && x.r === 'r-SR'), rev);
      ok(`${tag} 獎品浮動、SR 光掃、SSR 光芒動畫在跑`, rev.every(x => x.float.includes('dcFloat')) && rev.filter(x => x.r === 'r-SSR').every(x => x.before.includes('dcRays')) && rev.filter(x => x.r === 'r-SR').every(x => x.after.includes('dcSheen')), rev);
      await page.screenshot({ path: path.join(OUT, `gacha-reveal${sfx}.png`) });
      await page.evaluate(() => { DECOR._rng = null; });
      await clear();

      // ---- 寵物小屋 ----
      await page.evaluate(P => { const p = Store.profile; P.forEach((id, i) => { p.pets[id] = { lv: 1 + i % 3, xp: 0 }; }); p.activePet = 'solar_phoenix'; Store.saveProfile(); App.go('pets'); }, NEW_PETS);
      await clear();
      await page.waitForSelector('.pet-card');
      const petInfo = await page.evaluate(P => P.map(id => { const card = [...document.querySelectorAll('.pet-card')].find(c => c.querySelector('img') && c.querySelector('img').src.includes(`/pets/${id}/`)); const sp = card && card.querySelector('.pet-sp'), img = sp && sp.querySelector('img');
        return { id, found: !!card, cls: sp && sp.className, anim: img && getComputedStyle(img).animationName, star: sp && getComputedStyle(sp, '::before').animationName, loaded: img && img.complete && img.naturalWidth === 240 }; }), NEW_PETS);
      ok(`${tag} 8 隻新夥伴卡片都顯示手繪圖`, petInfo.every(x => x.found && x.loaded), petInfo);
      ok(`${tag} 新夥伴呼吸動畫、SR／SSR 閃光`, petInfo.every(x => (x.anim || '').includes('petBreathe')) && petInfo.filter(x => ['jade_kirin', 'solar_phoenix'].includes(x.id)).every(x => (x.star || '').includes('anStar')), petInfo);
      // 眨眼與呼吸換格：記錄 3 秒內 img.src 出現過的姿勢
      const frames = await page.evaluate(() => new Promise(res => { const img = [...document.querySelectorAll('.pet-card img')].find(i => i.src.includes('/pets/quokka/')); const seen = new Set(); const t = setInterval(() => seen.add(img.src.split('/').pop()), 60); setTimeout(() => { clearInterval(t); res([...seen]); }, 6000); }));
      ok(`${tag} 待機換格（idle0／idle1／blink 至少兩種）`, frames.length >= 2, frames);
      await page.locator('.pet-card').nth(16).scrollIntoViewIfNeeded(); await page.waitForTimeout(800);
      await page.screenshot({ path: path.join(OUT, `pet-house${sfx}.png`) });
      // 衣櫃：手繪新夥伴不能戴配件
      await page.evaluate(() => Screens.pets && 0);
      const pr = await page.evaluate(() => { const card = [...document.querySelectorAll('.pet-card')].find(c => c.querySelector('img') && c.querySelector('img').src.includes('/pets/penguin/')); const b = [...card.querySelectorAll('button')].find(x => x.textContent === '造型'); b.click(); return !!document.querySelector('#artNoAcc'); });
      ok(`${tag} 新夥伴衣櫃顯示「不能戴配件」`, pr);
      await clear();

      // ---- 營地：新場景＋新物件＋新夥伴 ----
      for (const [sc, tod] of [['scene_sunpalace', 'dusk'], ['scene_aurora', 'night']]) {
        await page.evaluate(([sc, tod, I]) => { const d = DECOR.ensure(); d.placed = []; I.forEach(id => { d.shards[id] = 4; }); if (!d.scenes.includes(sc)) d.scenes.push(sc); DECOR.setScene(sc); Store.settings.campTime = tod; Store.saveSettings();
          I.forEach((id, i) => DECOR.place(id, 0.08 + i * 0.12, i % 2 ? 0.2 : 0.55)); App.go('hub'); }, [sc, tod, NEW_ITEMS]);
        await clear();
        await page.waitForSelector('#camp .scene-fx');
        const camp = await page.evaluate(() => { const fx = document.querySelector('#camp .scene-fx'), bg = document.querySelector('#camp .scene-bg'); const objs = [...document.querySelectorAll('#camp .decor-obj .dc-img')];
          return { fx: fx.className, fxAnim: getComputedStyle(fx, '::before').animationName, drift: getComputedStyle(bg).animationName, objs: objs.length, objAnim: objs.map(o => getComputedStyle(o.querySelector('img')).animationName), pet: (document.querySelector('#cPet .pet-sp') || {}).className }; });
        ok(`${tag} 營地 ${sc}：背景漂移＋特效層＋8 件物件動畫＋SSR 夥伴`, camp.drift.includes('scDrift') && camp.fxAnim !== 'none' && camp.objs === 8 && camp.objAnim.every(a => a !== 'none') && /pet-r-SSR/.test(camp.pet || ''), camp);
        await page.locator('#camp').scrollIntoViewIfNeeded(); await page.waitForTimeout(1500);
        await page.locator('#camp').screenshot({ path: path.join(OUT, `camp-${sc.replace('scene_', '')}${sfx}.png`) });
      }
    } catch (e) { ok(`${tag} 流程例外`, false, String(e).slice(0, 600)); }
    finally {
      await page.evaluate(b => { localStorage.clear(); Object.entries(b).forEach(([k, v]) => localStorage.setItem(k, v)); }, backup);
      await ctx.close();
    }
  }
  ok('沒有頁面錯誤', errors.filter(e => !/Failed to load resource/.test(e)).length === 0, errors);
  await browser.close();
  fs.writeFileSync(path.join(OUT, 'qa.json'), JSON.stringify({ at: new Date().toISOString(), pass: results.filter(r => r.pass).length, total: results.length, results }, null, 1));
  console.log(`${results.filter(r => r.pass).length}/${results.length}`);
})();
