// OSLO 互動共用光線追跡引擎（純 JS，無外部資源）。assemble.py 會把本檔內嵌到每個互動 HTML。
// 慣例同 OSLO：長度 mm；半徑 r>0 曲率中心在右；r=0 代表平面；每個面的 t 是到下一面的距離；glass 是這個面「之後」的介質。
var OS = (function () {
  var GL = {
    AIR: { d: 1, F: 1, C: 1 },
    // Schott N-BK7（Sellmeier，λ = 0.58756／0.48613／0.65627 μm）：nd 四捨五入 = 1.5168；OSLO 內部用的就是這種多位數值，EFL 才會是 96.749205
    BK7: { d: sm(0.58756), F: sm(0.48613), C: sm(0.65627) }
  };
  function sm(l) { var l2 = l * l, B = [1.03961212, 0.231792344, 1.01046945], C = [0.00600069867, 0.0200179144, 103.560653], s = 1; for (var i = 0; i < 3; i++) s += B[i] * l2 / (l2 - C[i]); return Math.sqrt(s); }
  function idx(g, w) { g = (g || 'AIR').toUpperCase(); var G = GL[g]; if (!G) return NaN; return G[w || 'd']; }
  function curv(r) { return r ? 1 / r : 0; }
  // 近軸 y-nu 追跡：回傳每面的 y、n'u'
  function parax(S, y0, u0, w) {
    var n = 1, y = y0, u = u0, ys = [], us = [];
    for (var j = 0; j < S.length; j++) {
      var s = S[j], n2 = idx(s.glass, w), c = curv(s.r);
      var nu = n * u - y * c * (n2 - n);
      u = nu / n2; n = n2; ys.push(y); us.push(u);
      if (j < S.length - 1) y = y + s.t * u;
    }
    return { ys: ys, us: us, yl: y, ul: u, n: n };
  }
  // EFL、BFL（物在無限遠）。最後一面之後的距離不算進去。
  function efl(S, w) {
    var p = parax(S, 1, 0, w);
    if (Math.abs(p.ul) < 1e-12) return { efl: Infinity, bfl: Infinity };
    return { efl: -1 / p.ul, bfl: -p.yl / p.ul };
  }
  // 實際光線（3D、向量式 Snell）。P 在上一面頂點座標，K 單位方向。回傳每面交點或 null（沒打到／全反射）。
  function trace(S, P, K, w, imgT) {
    var pts = [], n = 1; P = P.slice(); K = K.slice();
    for (var j = 0; j < S.length; j++) {
      var s = S[j], c = curv(s.r), n2 = idx(s.glass, w);
      var B = K[2] - c * (P[0] * K[0] + P[1] * K[1] + P[2] * K[2]);
      var C = c * (P[0] * P[0] + P[1] * P[1] + P[2] * P[2]) - 2 * P[2];
      var D = B * B - c * C; if (D < 0) return null;
      var sd = C / (B + Math.sqrt(D));
      P = [P[0] + sd * K[0], P[1] + sd * K[1], P[2] + sd * K[2]];
      if (s.ap && Math.hypot(P[0], P[1]) > s.ap + 1e-9) return null;
      var N = [-c * P[0], -c * P[1], 1 - c * P[2]];
      var ci = N[0] * K[0] + N[1] * K[1] + N[2] * K[2], mu = n / n2;
      var q = 1 - mu * mu * (1 - ci * ci); if (q < 0) return null;
      var cr = Math.sqrt(q), g = cr - mu * ci;
      K = [mu * K[0] + g * N[0], mu * K[1] + g * N[1], mu * K[2] + g * N[2]];
      pts.push(P.slice()); n = n2;
      var t = (j < S.length - 1) ? s.t : (imgT == null ? s.t : imgT);
      P = [P[0], P[1], P[2] - t];
    }
    // 走到像面（z=0 of image plane）
    var sd2 = -P[2] / K[2];
    var I = [P[0] + sd2 * K[0], P[1] + sd2 * K[1], 0];
    return { pts: pts, img: I, K: K };
  }
  // 系統：{ S:[...], stop: 面索引, ebr: 入射光束半徑, ang: 視場角(度) }
  // 入射瞳：用近軸找主光線瞄準（主光線過光欄中心）。回傳入射瞳位置 zEP（相對第 1 面，左負右正）。
  function entrancePupil(sys, w) {
    var S = sys.S, k = sys.stop || 0;
    if (k === 0) return 0;
    // 從光欄中心往前追一條近軸光線（反向），求入射瞳位置：用兩條光線線性解
    function yAtStop(y1, u1) {
      var n = 1, y = y1, u = u1;
      for (var j = 0; j < k; j++) { var s = S[j], n2 = idx(s.glass, w), c = curv(s.r); u = (n * u - y * c * (n2 - n)) / n2; n = n2; y = y + s.t * u; }
      return y;
    }
    var a = yAtStop(0, 0.01), b = yAtStop(1, 0);   // y_stop = a*(u/0.01) + b*y1
    // 主光線：y1 = -zEP*u（從入射瞳中心出發），要 y_stop = 0：a*u/0.01 + b*(-zEP*u) = 0 → zEP = a/(0.01*b)
    return (a / 0.01) / b;
  }
  // 物在無限遠的一條光線：pupil 座標 (px,py) ∈ [-1,1]、視場角 ang（y 方向）
  function ray(sys, px, py, ang, w) {
    var zEP = entrancePupil(sys, 'd'), th = ang * Math.PI / 180;
    var K = [0, Math.sin(th), Math.cos(th)];
    var yEP = py * sys.ebr, xEP = px * sys.ebr;
    // 從入射瞳平面（z=zEP）上的點往回退到 z = -20 再出發（第一面前方）
    var z0 = Math.min(zEP, 0) - 20, s = (z0 - zEP) / K[2];
    var P = [xEP, yEP + s * K[1], z0];
    return trace(sys.S, P, K, w, sys.imgT);
  }
  // 近軸像面上的主光線高度、ray fan（橫向像差）
  function fan(sys, ang, w, N) {
    N = N || 21; var ch = ray(sys, 0, 0, ang, 'd'); if (!ch) return null;
    var Y = [], X = [];
    for (var i = 0; i < N; i++) {
      var p = -1 + 2 * i / (N - 1);
      var r = ray(sys, 0, p, ang, w); Y.push(r ? r.img[1] - ch.img[1] : NaN);
      var r2 = ray(sys, p, 0, ang, w); X.push(r2 ? r2.img[0] - ch.img[0] : NaN);
    }
    return { y: Y, x: X, chief: ch.img[1] };
  }
  // 慧差（實際光線）：上下緣光線在像面上的平均高度 − 主光線高度（子午慧差，mm）
  function coma(sys, ang, frac) {
    frac = frac || 1;
    var c = ray(sys, 0, 0, ang, 'd'), a = ray(sys, 0, frac, ang, 'd'), b = ray(sys, 0, -frac, ang, 'd');
    if (!c || !a || !b) return NaN;
    return (a.img[1] + b.img[1]) / 2 - c.img[1];
  }
  // 球差（實際光線）：邊緣光線在近軸像面上的高度（mm）
  function sph(sys, frac) {
    var a = ray(sys, 0, frac || 1, 0, 'd'); return a ? a.img[1] : NaN;
  }
  // 讓像面放在近軸焦點：回傳最後一面到像面的距離（= BFL）
  function withBFL(sys) { var e = efl(sys.S, 'd'); var c = JSON.parse(JSON.stringify(sys)); c.imgT = e.bfl; return c; }
  // OSLO 的 Solved (S) 孔徑：每面 = |近軸邊緣光線高| + |近軸主光線高|（最後一個元素是像面，用最後一面的 t 走到像面）
  function apertures(sys) {
    var S = sys.S, k = sys.stop || 0, th = Math.tan((sys.ang || 0) * Math.PI / 180);
    var zEP = entrancePupil(sys, 'd');
    function run(y, u) {
      var n = 1, out = [];
      for (var j = 0; j < S.length; j++) { var s = S[j], n2 = idx(s.glass, 'd'), c = curv(s.r); out.push(y); u = (n * u - y * c * (n2 - n)) / n2; n = n2; y = y + s.t * u; }
      out.push(y); return out;
    }
    var m = run(sys.ebr, 0), c = run(-zEP * th, th);
    return m.map(function (v, i) { return Math.abs(v) + Math.abs(c[i]); });
  }
  // 三階（Seidel）像差：Welford 寫法。回傳 SI（球差和）、SII（慧差和）與像面上的橫向像差（mm）。
  function seidel(sys) {
    var S = sys.S, th = Math.tan((sys.ang || 0) * Math.PI / 180), zEP = entrancePupil(sys, 'd');
    var n = 1, y = sys.ebr, u = 0, yb = -zEP * th, ub = th, SI = 0, SII = 0;
    for (var j = 0; j < S.length; j++) {
      var s = S[j], n2 = idx(s.glass, 'd'), c = curv(s.r);
      var A = n * (u + y * c), Ab = n * (ub + yb * c);
      var u2 = (n * u - y * c * (n2 - n)) / n2, ub2 = (n * ub - yb * c * (n2 - n)) / n2;
      var d = u2 / n2 - u / n;
      SI += -A * A * y * d; SII += -A * Ab * y * d;
      u = u2; ub = ub2; n = n2;
      if (j < S.length - 1) { y += s.t * u; yb += s.t * ub; }
    }
    // 已和講義 TW 輸出逐位比對：SA3 = SI/(2n'u')、CMA3 = SII/(2n'u')（弧矢慧差；子午慧差是它的 3 倍）
    return { SI: SI, SII: SII, cma3: SII / (2 * n * u), sa3: SI / (2 * n * u), comaT: 3 * SII / (2 * n * u), sa: SI / (2 * n * u) };
  }
  return { seidel: seidel, apertures: apertures, GL: GL, idx: idx, parax: parax, efl: efl, trace: trace, ray: ray, fan: fan, coma: coma, sph: sph, entrancePupil: entrancePupil, withBFL: withBFL };
})();
if (typeof module !== 'undefined') module.exports = OS;
