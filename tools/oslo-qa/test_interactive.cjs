// 實際操作 4 個互動（含錯誤輸入），桌機 1000px 與手機 390px 各跑一次，存截圖。
// 用法：NODE_PATH=E:\NEWTEST\skull-atlas-3d\node_modules node tools/oslo-qa/test_interactive.cjs
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const { pathToFileURL } = require('url');
const DIST = path.join(__dirname, 'dist');
const SHOT = path.join(__dirname, 'shots');
fs.mkdirSync(SHOT, { recursive: true });
const log = [];
let fail = 0;
function ok(cond, msg) { log.push((cond ? '✔ ' : '✘ ') + msg); if (!cond) fail++; }
async function txt(p, sel) { return (await p.locator(sel).innerText()).trim(); }
// 模擬「打字後離開欄位」：設值後只觸發一次 change（Playwright 的 fill 自己也會觸發 change，表格重畫後再觸發會蓋掉訊息）
async function setInput(p, sel, v) { await p.locator(sel).first().evaluate((el, v) => { el.focus(); el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); }, String(v)); }

async function surface(p, tag) {
  await p.click('#newok');
  ok((await txt(p, '#newmsg')).includes('File type'), tag + ' New：沒選類型 → 提示');
  await p.check('input[value=perfect]'); await p.click('#newok');
  ok((await txt(p, '#newmsg')).includes('Custom lens'), tag + ' New：選 Perfect lens → 提示改 Custom');
  await p.check('input[value=custom]'); await p.fill('#ns', '2'); await p.click('#newok');
  ok((await txt(p, '#newmsg')).includes('3 個面'), tag + ' New：2 個面 → 提示要 3 個面');
  await p.fill('#ns', '3'); await p.click('#newok');
  ok(await p.locator('#main').isVisible(), tag + ' New：3 個面 → 進入 Surface Data');
  await setInput(p, '#lens', 'PCX');
  await setInput(p, '#ebr', '10');
  ok((await txt(p, '#msg')).includes('直徑'), tag + ' EBR 打 10 → 提示那是直徑');
  await setInput(p, '#ebr', '5'); await setInput(p, '#ang', '20');
  await setInput(p, 'tr[data-i="0"] input[data-f="g"]', 'BK-7');
  ok((await txt(p, '#msg')).includes('找不到玻璃'), tag + ' 玻璃打 BK-7 → 找不到玻璃');
  await setInput(p, 'tr[data-i="0"] input[data-f="g"]', 'bk7');
  ok((await p.inputValue('tr[data-i="0"] input[data-f="g"]')) === 'BK7', tag + ' 小寫 bk7 → 自動變 BK7');
  await setInput(p, 'tr[data-i="1"] input[data-f="r"]', '50');
  ok((await txt(p, '#efl')).startsWith('-96.7492'), tag + ' 半徑填到第 2 面 → Efl 負值 ' + await txt(p, '#efl'));
  ok((await txt(p, '#msg')).includes('負透鏡'), tag + ' 半徑填錯面 → 提示負透鏡');
  await setInput(p, 'tr[data-i="1"] input[data-f="r"]', '0');
  await setInput(p, 'tr[data-i="0"] input[data-f="r"]', '50');
  await setInput(p, 'tr[data-i="0"] input[data-f="t"]', 'abc');
  ok((await txt(p, '#msg')).includes('不是數字'), tag + ' 厚度打 abc → 不是數字');
  await setInput(p, 'tr[data-i="0"] input[data-f="t"]', '4');
  await p.click('tr[data-i="2"] .bx[data-m="ap"]'); await p.click('.menu div:has-text("Aperture Stop (A)")');
  await setInput(p, 'tr[data-i="1"] input[data-f="t"]', '10');
  await setInput(p, 'tr[data-i="2"] input[data-f="t"]', '84.112075');
  ok((await txt(p, '#msg')).includes('手打'), tag + ' 手打 84.112 → 提示要用 Solve');
  await p.click('tr[data-i="2"] .bx[data-m="t"]'); await p.click('.menu div:has-text("Axial ray height")');
  await p.fill('#sval', 'x'); await p.click('#sok');
  ok(await p.locator('#sval').count() === 1, tag + ' Solve 值打 x → 視窗不關、要求數字');
  await p.fill('#sval', '0'); await p.click('#sok');
  await p.click('tr[data-i="2"] .bx[data-m="sp"]'); await p.click('.menu div:has-text("Drawn")');
  await p.click('.bx[data-m="spI"]'); await p.click('.menu div:has-text("Drawn")');
  const efl = await txt(p, '#efl');
  ok(efl === '96.749205', tag + ' 完成後 Efl = ' + efl);
  const solved = await p.locator('tr[data-i="2"] input[data-f="t"]').inputValue();
  ok(solved === '84.112075', tag + ' 第 3 面 Solve 厚度 = ' + solved);
  const aps = await p.$$eval('#tb tr', trs => trs.map(t => (t.querySelectorAll('input')[2] || {}).value));
  ok(aps[1] === '10.290581' && aps[2] === '9.050250' && aps[3] === '4.346913' && aps[4] === '35.213831', tag + ' 孔徑欄 = ' + aps.slice(1).join(' / '));
  ok((await p.locator('#steps li.ok').count()) === 11, tag + ' 任務清單 11 項全打勾');
  ok((await txt(p, '#msg')).includes('全部完成'), tag + ' 顯示全部完成');
  ok((await p.locator('#sv path').count()) >= 9, tag + ' 光路圖有畫出光線（path 數 ' + await p.locator('#sv path').count() + '）');
}
async function optimize(p, tag) {
  await p.click('#it10');
  ok((await txt(p, '#efl')) === '100.0000', tag + ' 只優化 EFL → EFL ' + await txt(p, '#efl'));
  const R = await p.inputValue('#Rn');
  ok(Math.abs(+R - 51.680011) < 1e-3, tag + ' R1 → ' + R + '（理論 51.680011）');
  ok((await txt(p, '#log')).includes('3.250795'), tag + ' 起始 MIN ERROR 3.250795（同講義 32 頁）');
  await setInput(p, '#w10', '1'); await p.click('#it10');
  ok((await txt(p, '#msg')).includes('變數不夠'), tag + ' 加 CMA3 但只有 R1 變數 → 提示變數不夠');
  await p.check('#vD'); await setInput(p, '#mnR', '40'); await setInput(p, '#mxR', '60'); await p.click('#it10');
  ok((await txt(p, '#msg')).includes('半徑'), tag + ' CV 上下限填成 40～60 → 提示那是半徑');
  await setInput(p, '#mnR', '-0.1'); await setInput(p, '#mxR', '0.1');
  await setInput(p, '#d21', 'EFL=100'); await p.click('#it10');
  ok((await txt(p, '#msg')).includes('OCM21-100.0'), tag + ' DEFINITION 打錯 → 提示寫法');
  await setInput(p, '#d21', 'OCM21-100.0'); await p.click('#it10');
  const e = await txt(p, '#efl'), c = await txt(p, '#cma'), d = await p.inputValue('#Dn');
  ok(e === '100.0000' && Math.abs(+c) < 1e-6 && Math.abs(+d - 9.135802) < 1e-3, tag + ' EFL＋CMA3 一起優化 → EFL ' + e + '、CMA3 ' + c + '、d ' + d);
  await p.uncheck('#vR'); await p.uncheck('#vD'); await p.click('#it1');
  ok((await txt(p, '#msg')).includes('No variables'), tag + ' 沒有變數 → No variables');
}
async function report(p, tag) {
  for (const k of ['完美', '球差', '慧差', '像散', '離焦', '畸變']) {
    await p.click(`#pre button:has-text("${k}")`);
    const o = await txt(p, '#out');
    if (k === '完美') {
      ok(o.includes('Strehl ≈ 1.00') && o.includes('繞射極限'), tag + ' 完美 → Strehl 1.00、繞射極限');
      const px = await p.evaluate(() => { const g = document.getElementById('cp').getContext('2d'); return [g.getImageData(75, 75, 1, 1).data[0], g.getImageData(10, 10, 1, 1).data[0]]; });
      ok(px[0] > 200 && px[1] < 40, tag + ' PSF 畫布：中心亮（R=' + px[0] + '）、角落暗（R=' + px[1] + '）');
    }
    if (k === '畸變') ok(o.includes('整個搬家') && /RMS = 0\.000/.test(o), tag + ' 畸變 → 光斑只搬家、波前 RMS 0（只有傾斜）：' + o.split('\n')[0]);
    if (k === '球差') ok(/Strehl ≈ 0\.[0-6]/.test(o), tag + ' 球差 1.5λ → Strehl 下降：' + o.match(/Strehl ≈ [\d.]+/)[0]);
  }
  // 2026-11-26 純學習：猜猜看測驗已移除，改成按預設按鈕顯示「怎麼認」說明
  ok(await p.locator('#qb, #quiz').count() === 0, tag + ' 沒有猜猜看測驗');
  await p.click('#pre button:has-text("慧差")');
  ok((await txt(p, '#how')).includes('彗星'), tag + ' 按慧差 → 說明怎麼認（彗星尾巴）');
}
async function tour(p, tag) {
  await p.click('.hot[data-k="Window"]');
  ok((await txt(p, '#out')).includes('Tile Windows'), tag + ' 點 Window → 說明 Tile Windows');
  // 2026-11-26 純學習：找找看、排順序測驗已移除，改成照正確順序列出、點一步看意義
  ok(await p.locator('#t2, #pool, #chk').count() === 0, tag + ' 沒有找找看／排順序測驗');
  await p.click('#t3');
  const items = await p.$$eval('#picked li', ls => ls.map(l => l.innerText));
  ok(items.length === 7 && items[0].includes('New Lens'), tag + ' 操作順序依正確順序列出 7 步');
  await p.click('#picked li[data-i="5"]');
  ok((await txt(p, '#out3')).includes('第 6 步在做什麼') && (await txt(p, '#out3')).includes('焦點'), tag + ' 點第 6 步 → 說明 solve 讓像面停在焦點');
  await p.click('#sq2');
  await p.click('#picked li[data-i="1"]');
  ok((await txt(p, '#out3')).includes('EFL − 100'), tag + ' 做優化第 2 步 → 說明操作數是目標');
}
(async () => {
  const b = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge', headless: true });
  for (const [w, h, m] of [[1000, 900, 'desk'], [390, 844, 'm390']]) {
    for (const [file, fn] of [['surface.html', surface], ['optimize.html', optimize], ['report.html', report], ['tour.html', tour]]) {
      const ctx = await b.newContext({ viewport: { width: w, height: h } });
      const p = await ctx.newPage(); const errs = [];
      p.on('pageerror', e => errs.push(String(e))); p.on('dialog', d => { errs.push('dialog ' + d.message()); d.dismiss(); });
      p.on('request', r => { if (!r.url().startsWith('file:') && !r.url().startsWith('data:')) errs.push('外部請求 ' + r.url()); });
      await p.goto(pathToFileURL(path.join(DIST, file)).href);
      const tag = `[${m} ${file}]`;
      try { await fn(p, tag); } catch (e) { ok(false, tag + ' 例外：' + e.message.split('\n')[0]); }
      const sw = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      ok(sw <= 1, tag + ' 無橫向捲動（' + sw + 'px）');
      ok(errs.length === 0, tag + ' 無 JS 錯誤／對話框／外部請求' + (errs.length ? '：' + errs.join(' | ') : ''));
      await p.screenshot({ path: path.join(SHOT, `${m}-${file.replace('.html', '')}.png`), fullPage: true });
      await ctx.close();
    }
  }
  await b.close();
  console.log(log.join('\n'));
  console.log(fail ? `失敗 ${fail} 項` : '全部通過');
  process.exitCode = fail ? 1 : 0;
})();
