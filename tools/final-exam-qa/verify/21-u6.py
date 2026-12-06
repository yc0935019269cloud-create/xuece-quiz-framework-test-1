# -*- coding: utf-8 -*-
"""驗算 src/21-u6.json（課 l2 單元六）。純標準函式庫。
依據：content/learn/physopt/physopt-u6-wave.json 的 l2（I ∝ A²、疊加公式）、l4（反射相位、抗反射膜）。"""
import cmath, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lesson1_common import check_q, check_answers, text_scan, practice_ids

NAME = '21-u6'
ok = lambda a, b, tol=1e-9: abs(a - b) <= tol


def superpose(A1, A2, dphi):
    """直接把兩個相量相加再平方（不用公式），用來驗證 I = I1 + I2 + 2√(I1I2)cosΔφ。"""
    return abs(A1 + A2 * cmath.exp(1j * dphi)) ** 2


def formula(I1, I2, dphi):
    return I1 + I2 + 2 * math.sqrt(I1 * I2) * math.cos(dphi)


# 公式本身：相量相加 vs 公式，隨機幾組
for A1, A2, d in ((1, 1, 0.3), (2, 1, 2.1), (3, 0.5, 4.0)):
    assert ok(superpose(A1, A2, d), formula(A1 ** 2, A2 ** 2, d), 1e-9)

# 例題 K6-1：自編題 physopt-u6-q-11，振幅一半 → 強度 1/4
r = (1 / 2) ** 2
print('K6-1 例題 u6-q-11：強度比 =', r, '→ (A) 1/4')
assert ok(r, 0.25)
check_q('physopt-u6-q-11', 'A')
# 例題 K6-1 第 2 題（自編題，無題庫 id）：強度 1/9 → 振幅 √(1/9) = 1/3 → (C)
amp = math.sqrt(1 / 9)
print('K6-1 例題 2（自編）：振幅比 =', round(amp, 6), '→ (C) 1/3')
assert ok(amp, 1 / 3, 1e-12) and ok(amp ** 2, 1 / 9, 1e-12)
assert not ok(amp, 1 / 9) and not ok(amp, 1 / 81)

# 例題 K6-2：113 第二次師 48（physopt-teacher-u6-3）抗反射膜 1/4 波長
lam, n_film, n_lens = 550e-9, 1.38, 1.50
d = lam / (4 * n_film)
flips = (1 < n_film) + (n_film < n_lens)       # 上下兩面各是不是低→高
dphi = 4 * math.pi * n_film * d / lam + flips * math.pi
print('K6-2 例題 teacher-u6-3：反轉次數 =', flips, ', d = λ/(4n) 時 cosΔφ =', round(math.cos(dphi), 6), '→ (C) 1/4 波長')
assert flips == 2 and ok(math.cos(dphi), -1, 1e-9)
# 1/2 波長（膜中）時反而加強
d2 = lam / (2 * n_film)
assert ok(math.cos(4 * math.pi * n_film * d2 / lam + 2 * math.pi), 1, 1e-9)
check_q('physopt-teacher-u6-3', 'C')
# 例題 K6-2 第 2 題：109 生特 31（physopt-s115b-u6b-109-331）MgF2 n=1.38、550 nm → d = λ/(4n) ≈ 99.6 ≈ 100 nm (A)
d331 = 550 / (4 * 1.38)
opts = {'A': 100, 'B': 275, 'C': 550, 'D': 1100}
print('K6-2 例題 2 109 生特 31：d = %.2f nm → (A) 100 nm' % d331)
assert min(opts, key=lambda k: abs(opts[k] - d331)) == 'A' and ok(d331, 99.64, 0.01)
assert ok(550 / 2, 275)
check_q('physopt-s115b-u6b-109-331', 'A')

# 例題 K6-3：自編題 physopt-u6-q-14，兩道 I0、Δφ = π/2 → 2I0
I = formula(1, 1, math.pi / 2)
print('K6-3 例題 u6-q-14：I =', round(I, 9), 'I0 → (C) 2I0')
assert ok(I, 2, 1e-9) and ok(formula(1, 1, 0), 4) and ok(formula(1, 1, math.pi), 0, 1e-9)
check_q('physopt-u6-q-14', 'C')
# 例題 K6-3 第 2 題：physopt-u6-q-9（自編題）路程差 1.5λ → Δφ = 3π → 完全破壞性 (A)
dphi9 = 2 * math.pi * 1.5
print('K6-3 例題 2 u6-q-9：Δφ/π =', round(dphi9 / math.pi, 6), ', I =', round(formula(1, 1, dphi9), 9), '→ (A)')
assert ok(math.cos(dphi9), -1, 1e-9) and ok(formula(1, 1, dphi9), 0, 1e-9)
check_q('physopt-u6-q-9', 'A')
# 審查 06：Δφ 是總相位差。起初同相才是全暗；若起初差 π，總相位差 4π 反而最亮
assert ok(formula(1, 1, dphi9 + math.pi), 4, 1e-9)
# 審查 07：空氣／1.38／1.50 四分之一波膜仍有約 1.41% 反射（理想消光需 n膜² = 1 × 1.50）
R = ((1.38 ** 2 - 1 * 1.50) / (1.38 ** 2 + 1 * 1.50)) ** 2
print('四分之一波膜殘餘反射 R = %.4f（≈1.4%%）；1.38² = %.4f' % (R, 1.38 ** 2))
assert ok(R, 0.0141, 0.0001) and ok(1.38 ** 2, 1.90, 0.005)
_t = __import__('json').dumps(__import__('_lesson1_common').frag(NAME), ensure_ascii=False)
assert '起初同相、同偏振，在同一介質傳播' in _t and '**總**相位差' in _t and '1.4%' in _t
assert '互相抵消' not in _t and '不反光' not in _t.replace('要完全不反光', '')

# 審查 20：國考／老師題例題的題幹與選項和題庫逐字相同
from _lesson1_common import check_orig
check_orig(NAME, '113 年第二次師 48', 'physopt-teacher-u6-3')
check_orig(NAME, '109 生特 31', 'physopt-s115b-u6b-109-331')

# 檢核題
c1 = 3 ** 2                                   # 振幅 3 倍 → 9 倍
c2 = 'B'                                      # 上表面 1→1.50 低→高 反轉；下表面 1.50→1 不反轉
assert (1 < 1.50) and not (1.50 < 1)
c3 = (math.sqrt(9) - math.sqrt(1)) ** 2       # Imin = 4
assert ok(c3, formula(9, 1, math.pi), 1e-9)
c4 = formula(1, 1, math.pi)                   # 0
print('檢核：9 倍 /', c2, '/ Imin =', c3, '/ Δφ=π →', round(c4, 9), '(D) 0')
assert c1 == 9 and ok(c3, 4) and ok(c4, 0, 1e-9)
check_answers(NAME, ['9', 'B', '4', 'D'])

# 實戰題號存在且無答案疑義
expect = {'physopt-u6-q-12': 'D', 'physopt-u6-q-24': 'D', 'physopt-u6-q-25': 'A',
          'physopt-u6-q-26': 'B', 'physopt-u6-q-22': 'C', 'physopt-s115b-u6b-108-10': 'A'}
assert practice_ids(NAME) == list(expect)
for k, v in expect.items():
    check_q(k, v)
# u6-q-12：兩道 I0 完全建設性 → 4I0（D）；u6-q-24：肥皂膜一次反轉、亮紋 d = λ/(4n) = 112.8 ≈ 113 nm（D）
assert ok(formula(1, 1, 0), 4)
d24 = 600 / (4 * 1.33)
o24 = {'A': 75, 'B': 226, 'C': 451, 'D': 113}
assert min(o24, key=lambda k: abs(o24[k] - d24)) == 'D' and ok(d24, 112.78, 0.01)

text_scan(NAME)
print('ALL OK')
