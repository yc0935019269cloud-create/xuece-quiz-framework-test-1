// 模擬考場 exam1/exam2 實測：正確與錯誤輸入，390px 與桌機，截圖到 shots/exam*.png
// 用法：NODE_PATH=E:\NEWTEST\skull-atlas-3d\node_modules node tools/oslo-qa/test_exam.cjs
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const { pathToFileURL } = require('url');
const DIR = path.join(__dirname, 'interactive');
const SHOT = path.join(__dirname, 'shots');
fs.mkdirSync(SHOT, { recursive: true });
const log = []; let fail = 0;
function ok(c, m) { log.push((c ? '✔ ' : '✘ ') + m); if (!c) fail++; }
const txt = async (p, s) => (await p.locator(s).innerText()).trim();
async function set(p, sel, v) { await p.locator(sel).first().evaluate((el, v) => { el.focus(); el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); }, String(v)); }
const C = (i, f) => `tr[data-i="${i}"] input[data-f="${f}"]`;

async function exam1(p, tag, shot) {
  await set(p, '#ebr', '40'); ok((await txt(p, '#hl')).includes('直徑'), tag + ' EBR 40 → 提示直徑');
  await set(p, '#ebr', '20');
  await set(p, '#wl', '630'); ok((await txt(p, '#hl')).includes('0.63'), tag + ' 波長 630 → 提示 µm');
  await set(p, '#wl', '0.63'); await set(p, '#ang', '0.000001');
  await set(p, C(0, 'r'), '-300'); ok((await txt(p, '#hints')).includes('R1 要正'), tag + ' R1 填負 → 提示');
  await set(p, C(0, 'r'), '300'); await set(p, C(0, 't'), '5'); ok((await txt(p, '#hints')).includes('F2 厚 10'), tag + ' 厚度 5 → 提示 F2 厚 10');
  await set(p, C(0, 't'), '10'); await set(p, C(0, 'g'), 'bk7'); ok((await txt(p, '#hints')).includes('第 1 片雙凸是 F2'), tag + ' 第 1 片填 BK7 → 提示');
  await set(p, C(0, 'g'), 'F2');
  await set(p, C(1, 'r'), '-300'); await set(p, C(2, 'r'), '400'); await set(p, C(2, 't'), '5'); await set(p, C(2, 'g'), 'BK7');
  await set(p, C(3, 'r'), 'inf'); ok((await txt(p, '#hints')).includes('填 0'), tag + ' 平面填 inf → 提示填 0');
  await set(p, C(3, 'r'), '0');
  ok(await p.locator(C(1, 't')).evaluate(el => el.readOnly), tag + ' 間距格唯讀（不可直接填）');
  ok((await txt(p, '#hints')).includes('要用最佳化'), tag + ' 間距起始 50 → 提示要用最佳化');
  await p.check('#solve');
  await p.click('#ite'); ok((await txt(p, '#omsg')).includes('先選'), tag + ' 沒選變數就 Iterate → 提示');
  await p.selectOption('#var', 'r1'); await p.selectOption('#op', 'efl200'); await p.click('#ite');
  ok((await txt(p, '#omsg')).includes('面 2 THICKNESS'), tag + ' 變數選半徑 → 提示');
  await p.selectOption('#var', 't2'); await p.selectOption('#op', 'efl0'); await p.click('#ite');
  ok((await txt(p, '#omsg')).includes('WGT 0'), tag + ' WGT 0 → 提示');
  ok(!(await txt(p, '#fin')).includes('全部完成'), tag + ' 未 Iterate 不算完成');
  await p.selectOption('#op', 'efl200'); await p.click('#ite');
  const g = +(await p.inputValue(C(1, 't')));
  ok(Math.abs(g - 67.864) < 0.01, tag + ' Iterate → 間距 ' + g + '（OSLO 67.864251）');
  const r = await txt(p, '#res');
  ok(/Efl（EFL）：200\.0/.test(r) || /Efl（EFL）：199\.9/.test(r), tag + ' EFL≈200：' + r.split('\n')[0]);
  const bfl = +r.match(/length：([\d.]+)/)[1]; ok(Math.abs(bfl - 138.70) < 0.05, tag + ' BFL ' + bfl + '（≈138.70）');
  ok(/F-number：5\.0/.test(r) || /F-number：4\.9999/.test(r), tag + ' F/5：' + r.match(/F-number：[\d.]+/)[0]);
  ok((await txt(p, '#fin')).includes('全部完成'), tag + ' 全部完成');
  await p.click('#reset'); ok((await p.inputValue('#ebr')) === '' && (await p.locator('#fin').innerText()) === '', tag + ' 重置');
  await p.click('#fill'); ok(!(await txt(p, '#fin')).includes('全部完成') && /Efl（EFL）：196\.3/.test(await txt(p, '#res')), tag + ' 照抄起始值 → 優化前 Efl≈196.3、未完成');
  await p.selectOption('#var', 't2'); await p.selectOption('#op', 'efl200'); await p.click('#ite');
  ok((await txt(p, '#fin')).includes('全部完成'), tag + ' 起始值＋Iterate → 全部完成');
  ok(/Petzval radius：-294\.7/.test(await txt(p, '#res')), tag + ' Petzval ≈ -294.7（OSLO -294.706964）');
  // 太強的半徑：無解
  await set(p, C(0, 'r'), '200'); await set(p, C(1, 'r'), '-200'); await set(p, C(2, 'r'), '150'); await p.click('#ite');
  ok((await txt(p, '#hl')).includes('到不了'), tag + ' 半徑 200 → 間距到不了 200');
  await p.click('#fill'); await p.click('#ite');
  if (shot) await p.screenshot({ path: path.join(SHOT, shot), fullPage: true });
}
async function exam2(p, tag, shot) {
  await set(p, '#ebr', '60'); ok((await txt(p, '#hl')).includes('直徑'), tag + ' EBR 60 → 提示直徑');
  await set(p, '#ebr', '30'); await set(p, '#wl', '643.8'); ok((await txt(p, '#hl')).includes('0.6438'), tag + ' 波長 643.8 → 提示 µm');
  await set(p, '#wl', '0.6438');
  await set(p, '#r1', '100'); await set(p, '#t1', '20'); await set(p, '#g1', 'bk7'); await set(p, '#r2', '100');
  ok((await txt(p, '#hints')).includes('R2 要負'), tag + ' R2 填正 → 提示');
  await set(p, '#r2', '-100'); await p.check('#solve');
  let r = await txt(p, '#res');
  ok(/Efl：100\.5/.test(r) && /Back focal length：93\.7/.test(r), tag + ' EFL/BFL：' + r.replace(/\n/g, ' '));
  ok(/邊緣厚度[^：]*：10\.7[89]/.test(r), tag + ' 邊緣厚度 ≈10.79');
  const l0 = +r.match(/縱向球差（邊緣光線）：(-?[\d.]+)/)[1]; ok(Math.abs(l0 + 15.05) < 0.05, tag + ' 優化前球差 ' + l0 + '（≈-15.05）');
  await p.click('#opt'); ok((await txt(p, '#omsg')).includes('先按'), tag + ' 沒存優化前就優化 → 提示');
  await p.click('#save');
  await set(p, '#t1', '1'); ok((await txt(p, '#hints')).includes('厚度 20'), tag + ' 厚度 1 → 提示');
  await set(p, '#t1', '20');
  await set(p, '#r1', '31'); await set(p, '#r2', '-31'); ok((await p.locator('#edgew .warn').count()) === 1, tag + ' R=±31 → 邊緣厚度警告：' + (await txt(p, '#res')).split('\n')[2]);
  await set(p, '#r1', '100'); await set(p, '#r2', '-100');
  await p.uncheck('#fixefl'); await p.click('#opt');
  ok((await txt(p, '#omsg')).includes('EFL 沒固定'), tag + ' 不固定 EFL → 警告：' + (await txt(p, '#res')).split('\n')[0]);
  await p.click('#reset'); await p.click('#fill'); await p.click('#save'); await p.click('#opt');
  r = await txt(p, '#res');
  const l1 = +r.match(/縱向球差（邊緣光線）：(-?[\d.]+)/)[1], e1 = +r.match(/Efl：([\d.]+)/)[1];
  const R1 = +(await p.inputValue('#r1')), R2 = +(await p.inputValue('#r2'));
  ok(Math.abs(l1 + 9.68) < 0.1 && Math.abs(R1 - 61) < 3 && Math.abs(R2 + 304) < 20, `${tag} 優化後 R1=${R1} R2=${R2} 球差 ${l1}（≈61/-304/-9.68）`);
  ok(Math.abs(e1 - 100.56) < 0.5, tag + ' 優化後 EFL ' + e1);
  ok((await txt(p, '#fin')).includes('全部完成'), tag + ' 全部完成');
  await p.uncheck('#same'); ok((await txt(p, '#fs')).includes('刻度不同'), tag + ' 不同刻度 → 警告'); await p.check('#same');
  ok((await p.locator('#fa polyline').count()) === 1 && (await p.locator('#fb polyline').count()) === 1, tag + ' 前後 ray fan 都畫出');
  if (shot) await p.screenshot({ path: path.join(SHOT, shot), fullPage: true });
}
(async () => {
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true });
  for (const [w, h, m] of [[390, 844, 'm390'], [1000, 900, 'desk']]) {
    for (const [file, fn, shot] of [['exam1.html', exam1, `exam1-${m}.png`], ['exam2.html', exam2, `exam2-${m}.png`]]) {
      const ctx = await b.newContext({ viewport: { width: w, height: h } });
      const p = await ctx.newPage(); const errs = [];
      p.on('pageerror', e => errs.push(String(e))); p.on('dialog', d => { errs.push('dialog'); d.dismiss(); });
      p.on('request', r => { if (!r.url().startsWith('file:') && !r.url().startsWith('data:')) errs.push('外部請求 ' + r.url()); });
      await p.goto(pathToFileURL(path.join(DIR, file)).href);
      const tag = `[${m} ${file}]`;
      try { await fn(p, tag, shot); } catch (e) { ok(false, tag + ' 例外：' + e.message.split('\n')[0]); }
      const sw = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      ok(sw <= 1, tag + ' 無橫向捲動（' + sw + 'px）');
      ok(errs.length === 0, tag + ' 無 JS 錯誤／外部請求' + (errs.length ? '：' + errs.join('|') : ''));
      await ctx.close();
    }
  }
  await b.close();
  console.log(log.join('\n')); console.log(fail ? `失敗 ${fail} 項` : '全部通過');
  process.exitCode = fail ? 1 : 0;
})();
