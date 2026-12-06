# -*- coding: utf-8 -*-
"""驗算 src/23-u9.json（課 l4 單元九）。純標準函式庫。
依據：physopt-u9-accommodation.json l2（Ao = UF − U）、l3（框架傳遞式、精確式、近似式 Ao ≈ As(1 + 2dvPs)、遠視 Ao > As）。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lesson1_common import check_q, check_answers, text_scan, practice_ids

NAME = '23-u9'
ok = lambda a, b, tol=0.005: abs(a - b) <= tol


def Ao_naked(UF, dist_m):
    """裸眼／隱形：Ao = UF − U，物在眼前 → U = −1/距離。"""
    return UF - (-1 / dist_m)


def Ao_spec(Ps, d, obj_from_lens):
    """框架精確（傳遞式）：看遠、看近都換到角膜平面再相減。"""
    UF = Ps / (1 - d * Ps)
    Vs = -1 / obj_from_lens + Ps
    U = Vs / (1 - d * Vs)
    return UF - U


def Ao_exact_formula(As, Ps, d):
    return As / ((1 - d * Ps) * (1 - d * (Ps - As)))


def Ao_approx(As, Ps, d):
    return As * (1 + 2 * d * Ps)


# 精確式＝傳遞式
for Ps, d, x in ((-10, 0.015, 0.20), (12, 0.014, 0.25), (5, 0.012, 0.25)):
    assert ok(Ao_spec(Ps, d, x), Ao_exact_formula(1 / x, Ps, d), 1e-9)

# K9-1 例題 108 師特 45：−2 D 看 12.5 cm → 6 D
a = Ao_naked(-2, 0.125)
print('108 師特 45：Ao = %.2f → (C) 6.0' % a)
assert ok(a, 6.0)
check_q('physopt-s115b-u9-108-145', 'C')
# K9-1 例題 2：111 師高 37（physopt-s115b-u9-111-37）全矯正隱形 UF=0、10 cm → 10 D (D)；裸眼誤用 −4 → 6 D
a37 = Ao_naked(0, 0.10)
print('111 師高 37：Ao = %.2f → (D) 10 D（誤用 UF=−4 得 %.2f）' % (a37, Ao_naked(-4, 0.10)))
assert ok(a37, 10.0) and ok(Ao_naked(-4, 0.10), 6.0)
check_q('physopt-s115b-u9-111-37', 'D')
# 卡片表格：看 33.3 cm（U = −3）
assert ok(0 - (-3), 3) and ok(-1 - (-3), 2) and ok(1 - (-3), 4)

# K9-2 例題 107 師高 38：−10 D、15 mm、鏡前 20 cm
ap = Ao_approx(5, -10, 0.015)
ex = Ao_spec(-10, 0.015, 0.20)
UF = -10 / 1.15
U = -15 / (1 + 0.015 * 15)
print('107 師高 38：近似 %.2f、精確 %.3f（UF %.2f、U %.2f）→ (A) +3.54' % (ap, ex, UF, U))
opts = {'A': 3.54, 'B': 8.70, 'C': 12.24, 'D': 20.94}
assert min(opts, key=lambda k: abs(opts[k] - ap)) == 'A'
assert min(opts, key=lambda k: abs(opts[k] - ex)) == 'A'
assert ok(ap, 3.50) and ok(ex, 3.54, 0.01) and ok(UF, -8.70) and ok(U, -12.24)
# 詳解寫的數字：近似 3.50（不等於 3.54）、UF −8.696、U −12.245、精確 3.549
assert abs(ap - 3.54) > 0.03 and ok(UF, -8.696, 0.0005) and ok(U, -12.245, 0.0005)
assert ok(UF - U, 3.549, 0.0005) and ok(ex, 3.549, 0.0005)
_t = __import__('json').dumps(__import__('_lesson1_common').frag(NAME), ensure_ascii=False)
assert '3.549' in _t and '3.50 D' in _t
check_q('physopt-s115b-u9-107-38', 'A')
# K9-2 例題 2：107 師高 7（physopt-s115b-u9-107-7）−7 D、15 mm、角膜前 20 cm → 鏡前 18.5 cm
As7 = 1 / 0.185
ap7 = Ao_approx(As7, -7, 0.015)
ex7 = Ao_spec(-7, 0.015, 0.185)
UF7 = -7 / (1 + 0.015 * 7)
Vs7 = -As7 - 7
U7 = Vs7 / (1 + 0.015 * -Vs7)
o7 = {'A': 2.00, 'B': 4.13, 'C': 10.46, 'D': 16.79}
print('107 師高 7：As %.3f、近似 %.3f、精確 %.3f（UF %.3f、U %.3f）→ (B) 4.13' % (As7, ap7, ex7, UF7, U7))
assert ok(As7, 5.41, 0.005) and ok(ap7, 4.27, 0.005) and ok(ex7, 4.13, 0.01)  # 不四捨五入 4.124；中間值取兩位 −6.33−(−10.46)=4.13
assert ok(round(UF7, 2) - round(U7, 2), 4.13, 1e-9)
assert ok(UF7, -6.33, 0.005) and ok(U7, -10.46, 0.005) and ok(abs(UF7) + abs(U7), 16.79, 0.01)
assert min(o7, key=lambda k: abs(o7[k] - ap7)) == 'B' and min(o7, key=lambda k: abs(o7[k] - ex7)) == 'B'
check_q('physopt-s115b-u9-107-7', 'B')
# 審查 03：保留精度到最後 = 4.1243（不是 4.13）；最接近 (B)
print('107 師高 7 精算：UF %.4f、U %.4f、Ao %.4f' % (UF7, U7, ex7))
assert ok(UF7, -6.3348, 0.00005) and ok(U7, -10.4592, 0.00005) and ok(ex7, 4.1243, 0.00005)
assert round(ex7, 2) == 4.12 and '4.1243' in _t and '≈ 4.13 D。' not in _t
# 審查 04：近似式條件。一階展開 As(1 + 2dPs − dAs)；低度遠視 +0.25、12 mm、鏡前 25 cm 精算 Ao < As
lo = Ao_spec(0.25, 0.012, 0.25)
print('+0.25 D 精算 Ao = %.4f（As 4.00）' % lo)
assert ok(lo, 3.84, 0.005) and lo < 4 and ok(Ao_exact_formula(4, 0.25, 0.012), lo, 1e-9)
for As_, Ps_ in ((4, 5), (5, -10), (4, 12), (4, 0.25)):
    eps = 1e-6                                     # 對 d 的一階係數 = As(2Ps − As)，證明多一項 −dAs
    slope = (Ao_exact_formula(As_, Ps_, eps) - As_) / eps
    assert ok(slope, As_ * (2 * Ps_ - As_), 0.01), (As_, Ps_, slope)
assert Ao_spec(5, 0.012, 0.25) > 4      # 檢核 +5 D：精算也是遠視較吃力
assert '−dAs' in _t and '3.84 D' in _t

# K9-3 卡片表格：±12 D、14 mm、鏡前 25 cm
m = Ao_spec(-12, 0.014, 0.25)
h = Ao_spec(12, 0.014, 0.25)
print('±12 D：近視 Ao %.2f、遠視 Ao %.2f（As 4.00）' % (m, h))
assert ok(m, 2.80) and ok(h, 5.41) and m < 4 < h
# K9-3 例題 108 師高 14 的數字感：+8 隱形 vs 框架（12 mm），看角膜前 33.3 cm
for dist in (0.333, 1 / 3):
    Fs = 8 / (1 + 0.012 * 8)
    hyp = Ao_spec(Fs, 0.012, dist - 0.012)
    Fs_m = -8 / (1 - 0.012 * 8)
    myo = Ao_spec(Fs_m, 0.012, dist - 0.012)
    assert ok(hyp, 3.59, 0.006) and ok(myo, 2.46, 0.006) and ok(1 / dist, 3.00, 0.01)
print('+8 D 框架 %.2f / 隱形 3.00；−8 D 框架 %.2f' % (hyp, myo))
check_q('physopt-s115b-u9-108-14', 'B')
# K9-3 例題 2：109 師特 44（physopt-s115b-u9-109-144）近視隱形換框架 → 框架較省力 (B)；數字感 −8 D 框架 2.46 < 3.00
assert myo < 3.0 and hyp > 3.0
check_q('physopt-s115b-u9-109-144', 'B')
# 卡片：近似式括號 遠視 > 1、近視 < 1
assert 1 + 2 * 0.014 * 12 > 1 > 1 + 2 * 0.014 * -12

# K9-4 例題 106 師高 45：+5 戴 +3 隱形、角膜前 10 cm → 12 D
a = Ao_naked(5 - 3, 0.10)
print('106 師高 45：Ao = %.2f → (D) +12.00' % a)
assert ok(a, 12.0)
check_q('physopt-s115b-u9-106-45', 'D')
# 審查 24：K9-4 標「老師的準備建議」，intro 改 3 個會考點
assert '3 個會考點＋1 個老師的準備建議' in _t and 'K9-4 老師的準備建議' in _t and '4 個會考點' not in _t

# 審查 20：國考／老師題例題的題幹與選項和題庫逐字相同
from _lesson1_common import check_orig
for key, qid in (('108 師特 45', 'physopt-s115b-u9-108-145'), ('111 師高 37', 'physopt-s115b-u9-111-37'),
                 ('107 師高 38', 'physopt-s115b-u9-107-38'), ('107 師高 7', 'physopt-s115b-u9-107-7'),
                 ('108 師高 14', 'physopt-s115b-u9-108-14'), ('109 師特 44', 'physopt-s115b-u9-109-144'),
                 ('106 師高 45', 'physopt-s115b-u9-106-45')):
    check_orig(NAME, key, qid)

# 檢核題
c1 = Ao_naked(2, 0.50)                 # 4.00
c2 = Ao_approx(4, 5, 0.012)            # 4.48 → C
c2_wrong = Ao_approx(4, -5, 0.012)     # 3.52 誘答
print('檢核：%.2f / %.2f (C) / A / B' % (c1, c2))
assert ok(c1, 4.0) and ok(c2, 4.48) and ok(c2_wrong, 3.52)
assert Ao_spec(-12, 0.014, 0.25) < 4   # 近視 Ao < As → A
check_answers(NAME, ['4', 'C', 'A', 'B'])

# 實戰
expect = {'physopt-s115b-u9-106-202': 'B', 'physopt-s115b-u9-110-249': 'B',
          'physopt-s115b-teacher-u9-12': 'C', 'physopt-s115b-teacher-u9-9': 'C',
          'physopt-s115b-u9-114-36': 'B', 'physopt-s115b-u9-110-44': 'B'}
assert practice_ids(NAME) == list(expect)
for k, v in expect.items():
    check_q(k, v)
assert ok(Ao_spec(-10, 0.012, 0.333 - 0.012), 2.40, 0.01)     # 106 生普 2
assert ok(Ao_spec(-5, 0.0125, 0.40), 2.15, 0.01)              # 110 生普 49
assert ok(Ao_naked(1, 1 / 3), 4.0)                            # 講義例題 3

text_scan(NAME)
print('ALL OK')
