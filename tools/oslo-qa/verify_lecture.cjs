// 用 engine.js 重算講義 intro-19～37 的每一個數字（EFL、Solve 厚度、孔徑、SA3、CMA3、優化後光欄位置）。
// 用法：node tools/oslo-qa/verify_lecture.cjs
const OS = require('./engine.js');
function sys(R1, d) {
  const S = [{ r: R1, t: 4, glass: 'BK7' }, { r: 0, t: d, glass: 'AIR' }, { r: 0, t: 0, glass: 'AIR' }];
  S[2].t = OS.efl(S, 'd').bfl;                 // AST 的 THICKNESS：Axial ray height solve = 0
  return { S, stop: 2, ebr: 5, ang: 20 };
}
let fail = 0;
function cmp(name, got, want, tol) { const ok = Math.abs(got - want) <= (tol || 1.5e-6); if (!ok) fail++; console.log((ok ? '✔ ' : '✘ ') + name + '：講義 ' + want + '　算出 ' + got.toFixed(6)); }
function state(title, R1, d, L) {
  console.log('— ' + title + `（R1=${R1}、第 2 面厚 ${d}）`);
  const s = sys(R1, d), e = OS.efl(s.S, 'd'), ap = OS.apertures(s), sd = OS.seidel(s);
  if (L.efl != null) cmp('EFL', e.efl, L.efl);
  if (L.solve != null) cmp('AST 厚度（Solve）', s.S[2].t, L.solve);
  (L.ap || []).forEach((v, i) => { if (v != null) cmp(['第 1 面', '第 2 面', 'AST', 'IMS'][i] + ' 孔徑', ap[i], v); });
  if (L.sa3 != null) cmp('SA3', sd.sa3, L.sa3);
  if (L.cma3 != null) cmp('CMA3', sd.cma3, L.cma3, 2e-6);
  return s;
}
state('intro-23 輸入完成', 50, 10, { efl: 96.749205, solve: 84.112075, ap: [10.290581, 9.050250, 4.346913, 35.213831], sa3: -0.014538, cma3: 0.001694 });
const R = 100 * (OS.idx('BK7', 'd') - 1);
cmp('intro-33 只優化 EFL 後的 R1', R, 51.680011);
state('intro-33/34 EFL=100 後', 51.680011, 10, { efl: 100, solve: 87.362869, ap: [10.264868, null, 4.368143, 36.397023], sa3: -0.013612, cma3: 0.001111 });
// CMA3 = 0 的光欄位置（二分法）
let a = 0.1, b = 40; const f = d => OS.seidel(sys(R, d)).cma3;
for (let i = 0; i < 100; i++) { const m = (a + b) / 2; if (f(a) * f(m) <= 0) b = m; else a = m; }
cmp('intro-37 CMA3=0 的第 2 面厚度', (a + b) / 2, 9.135802);
state('intro-37 最終', 51.680011, 9.135802, { efl: 100, solve: 88.227067, ap: [9.856783, 8.637010, 4.411353, 36.397023], sa3: -0.013612, cma3: 0 });
console.log(fail ? `有 ${fail} 項不一致` : '全部和講義一致');
process.exitCode = fail ? 1 : 0;
