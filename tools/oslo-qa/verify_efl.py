"""獨立驗算 EFL／BFL（矩陣法＋厚透鏡公式），並和 engine.js（node）比對。
用法：python tools/oslo-qa/verify_efl.py
不依賴 engine.js 的算法：這裡用 ABCD 折射／平移矩陣重新算一次。
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
N = {'AIR': 1.0, 'BK7': 1.5168}


def _sellmeier_bk7(lam=0.58756):
    B = [1.03961212, 0.231792344, 1.01046945]
    C = [0.00600069867, 0.0200179144, 103.560653]
    l2 = lam * lam
    return (1 + sum(b * l2 / (l2 - c) for b, c in zip(B, C))) ** 0.5


NBK7_SELLMEIER = _sellmeier_bk7()

# (名稱, 面列表[(半徑, 到下一面厚度, 之後玻璃)], 講義或預期值)
CASES = json.load(open(os.path.join(HERE, 'cases.json'), encoding='utf-8'))


def abcd(surfs):
    # 光線向量 (y, n·u)；折射 [[1,0],[-P,1]]、平移 [[1,t/n],[0,1]]
    M = [[1.0, 0.0], [0.0, 1.0]]
    n = 1.0
    for i, (r, t, g) in enumerate(surfs):
        n2 = N[g.upper()]
        P = 0.0 if r == 0 else (n2 - n) / r
        R = [[1.0, 0.0], [-P, 1.0]]
        M = [[R[0][0] * M[0][0] + R[0][1] * M[1][0], R[0][0] * M[0][1] + R[0][1] * M[1][1]],
             [R[1][0] * M[0][0] + R[1][1] * M[1][0], R[1][0] * M[0][1] + R[1][1] * M[1][1]]]
        n = n2
        if i < len(surfs) - 1:
            T = [[1.0, t / n], [0.0, 1.0]]
            M = [[T[0][0] * M[0][0] + T[0][1] * M[1][0], T[0][0] * M[0][1] + T[0][1] * M[1][1]],
                 [T[1][0] * M[0][0] + T[1][1] * M[1][0], T[1][0] * M[0][1] + T[1][1] * M[1][1]]]
    A, B = M[0][0], M[0][1]
    C = M[1][0]
    efl = -1.0 / C          # 系統屈光力 = −C（像方在空氣）
    bfl = -A / C            # 平行光入射，最後一面後 y=0 的距離
    return efl, bfl


def ynu(surfs, y, u):
    """近軸追跡，回傳每面高度＋像面高度（最後一面用自己的 t 走到像面）。"""
    n, hs = 1.0, []
    for r, t, g in surfs:
        n2 = N[g.upper()]
        hs.append(y)
        c = 0.0 if r == 0 else 1.0 / r
        u = (n * u - y * c * (n2 - n)) / n2
        n = n2
        y = y + t * u
    hs.append(y)
    return hs


def apertures(surfs, stop, ebr, field):
    """OSLO 的 S 孔徑 = |邊緣光線高| + |主光線高|。主光線用兩條光線線性組合，使它在光欄處高度為 0。"""
    import math
    u = math.tan(math.radians(field))
    m = ynu(surfs, ebr, 0.0)
    a = ynu(surfs, 0.0, u)      # 從第 1 面頂點出發、斜率 u
    b = ynu(surfs, 1.0, 0.0)    # 高 1、平行
    k = -a[stop] / b[stop]      # 主光線 = a + k·b，在光欄處為 0
    ch = [ai + k * bi for ai, bi in zip(a, b)]
    return [abs(p) + abs(q) for p, q in zip(m, ch)]


def thick(r1, r2, t, n):
    c1 = 0 if r1 == 0 else 1 / r1
    c2 = 0 if r2 == 0 else 1 / r2
    P = (n - 1) * (c1 - c2 + (n - 1) * t * c1 * c2 / n)
    f = 1 / P
    bfl = f * (1 - (n - 1) * t * c1 / n)
    return f, bfl


def main():
    node = os.path.join(HERE, '_efl_node.cjs')
    ok = True
    for c in CASES:
        s = [tuple(x) for x in c['surfs']]
        e, b = abcd(s)
        line = f"{c['name']}: 矩陣法 EFL={e:.4f} BFL={b:.4f}"
        if len(s) == 2 and s[0][2].upper() != 'AIR':
            f2, b2 = thick(s[0][0], s[1][0], s[0][1], N[s[0][2].upper()])
            line += f" ｜厚透鏡公式 EFL={f2:.4f} BFL={b2:.4f}"
        args = ['node', node, json.dumps(c['surfs'])]
        if 'stop' in c:
            args += [str(c['stop']), str(c['ebr']), str(c['field'])]
        out = subprocess.run(args, capture_output=True, text=True)
        vals = list(map(float, out.stdout.split()))
        je, jb = vals[0], vals[1]
        line += f" ｜engine.js EFL={je:.6f} BFL={jb:.6f}"
        N['BK7'] = NBK7_SELLMEIER
        e_s, b_s = abcd(s)
        N['BK7'] = 1.5168
        if abs(je - e_s) > 1e-6 or abs(jb - b_s) > 1e-6:   # engine.js 用 Sellmeier n_d
            ok = False
            line += '  ✘ 不一致'
        exp = c.get('expect', {})
        tol = exp.get('tol', 0.01)
        # n=1.5168（四位小數）會差 2e-5 mm；OSLO 用 Sellmeier 算 n_d=1.51680011，用它要 6 位小數全對
        N['BK7'] = NBK7_SELLMEIER
        es, bs = abcd(s)
        N['BK7'] = 1.5168
        for key, val, vs in (('efl', e, es), ('solve', b, bs)):
            if key in exp:
                flag = '✔' if abs(val - exp[key]) <= max(tol, 5e-5) and abs(vs - exp[key]) <= 1e-6 else '✘'
                ok = ok and flag == '✔'
                line += f"\n    講義 {key.upper()}={exp[key]}  腳本(n=1.5168)={val:.6f}  腳本(Sellmeier n={NBK7_SELLMEIER:.8f})={vs:.6f} {flag}"
        if 'ap' in exp:
            py = apertures(s, c['stop'], c['ebr'], c['field'])
            for i, (a, pj, jj) in enumerate(zip(exp['ap'], py, vals[2:])):
                flag = '✔' if abs(a - pj) <= 2e-6 and abs(pj - jj) <= 1e-6 else '✘'
                ok = ok and flag == '✔'
                line += f"\n    孔徑第 {i + 1} 列：講義 {a}  python={pj:.6f}  engine.js={jj:.6f} {flag}"
        print(line)
    print('全部一致' if ok else '有不一致')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
