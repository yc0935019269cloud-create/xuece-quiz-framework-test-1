# -*- coding: utf-8 -*-
"""驗算 src/22-u7u8.json（課 l3 單元七・八）。純標準函式庫。
依據：physopt-u7-eye.json l2、l3（模型眼數字）；physopt-u8-refraction.json l2（2.7 D/mm）、l4（頂點距離，更正後寫法 Fs = 1/(1/Uc + d)）。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lesson1_common import check_q, check_answers, text_scan, practice_ids

NAME = '22-u7u8'
ok = lambda a, b, tol=0.005: abs(a - b) <= tol

# ---- K7-1 精密模型眼數字（由教材給的 r、n、d 重算）----
n_air, n_c, n_aq = 1.0, 1.376, 1.336
P1 = (n_c - n_air) / 0.0077
P2 = (n_aq - n_c) / 0.0068
Pc = P1 + P2 - (0.0005 / n_c) * P1 * P2
print('角膜前 %.2f、後 %.2f、整片 %.2f D' % (P1, P2, Pc))
assert ok(P1, 48.83) and ok(P2, -5.88) and ok(Pc, 43.05, 0.01)
Pe = 43.05 + 19.11 - (0.00573 / n_aq) * 43.05 * 19.11
print('全眼 Pe ≈ %.2f D（教材 58.64，差為四捨五入）' % Pe)
assert ok(Pe, 58.64, 0.02)
f1 = -1 / 58.64 * 1000
f2 = n_aq / 58.64 * 1000
HN = (n_aq - 1) / 58.64 * 1000
print('f1 %.2f、f2 %.2f、H→N %.2f mm' % (f1, f2, HN))
assert ok(f1, -17.05, 0.01) and ok(f2, 22.78, 0.01) and ok(HN, 5.73, 0.01)
assert ok(1.35 + HN, 7.08, 0.01) and ok(1.60 + HN, 7.33, 0.01)
assert ok(1.60 + f2, 24.385, 0.01)
assert ok(3.6 + 3.6 + 16.8, 24.00) and ok(24.00 - 7.33, 16.67)
# 審查 08：像方 P = n′/f₂、物方 P = −n/f₁（1/f₂ 只有 43.9 D，不是全眼屈光力）
assert ok(n_aq / 0.02278, 58.65, 0.01) and ok(-1 / -0.01705, 58.65, 0.01) and ok(1 / 0.02278, 43.90, 0.01)
# F₁ 位置 = H₁ + f₁ = 1.35 − 17.05 = −15.70（原表 −15.71）
assert ok(1.35 + f1, -15.71, 0.015) and ok(1.35 - 17.05, -15.70, 1e-9)
# 審查 22：完整六面表（physopt-u7-eye.json「六個面各有多強」），由 r、n 重算
n_cx, n_core = 1.386, 1.406
six = [(1.0, n_c, 0.0077, 48.83), (n_c, n_aq, 0.0068, -5.88), (n_aq, n_cx, 0.0100, 5.00),
       (n_cx, n_core, 0.00791, 2.53), (n_core, n_cx, -0.00576, 3.47), (n_cx, n_aq, -0.0060, 8.33)]
for na, nb, r, want in six:
    assert ok((nb - na) / r, want, 0.006), (na, nb, r, (nb - na) / r)
print('六面：', [round((nb - na) / r, 2) for na, nb, r, _ in six])
# 簡化眼
nps = 1.333
assert ok(nps / 60 * 1000, 22.22, 0.01) and ok(-1 / 60 * 1000, -16.67, 0.01)
assert ok((nps - 1) / 60 * 1000, 5.55, 0.01) and ok(22.22 - 5.55, 16.67)
# 折射率排序（111 師高 34）：水晶體 > 角膜 > 房水 = 玻璃體
lens_lo, n_vit = 1.386, 1.336
assert lens_lo > n_c > n_aq == n_vit
check_q('physopt-s115b-teacher-u7-5', 'D')
# 109 師特 12：角膜後表面 6.8 mm，選項 7.700 錯
assert 0.0068 != 0.0077
check_q('physopt-s115b-teacher-u7-4', 'B')

# ---- K8-1 眼軸 1 mm ≈ 2.7 D（112 師高 38）----
dUdL = -nps / 0.02222 ** 2 / 1000   # D/mm
print('dU/dL = %.3f D/mm → (B) −2.70 D' % dUdL)
assert ok(dUdL, -2.70, 0.01)
check_q('physopt-s115b-u8-112-38', 'B')
# 例題 K8-1 第 2 題：114 師高 33（physopt-s115b-u8-114-33）1 D ÷ 2.7 ≈ 0.37 mm ≈ 1/3 mm → (C)
mm_per_D = 1 / 2.7
print('114 師高 33：1 D ≈ %.3f mm ≈ 1/3 mm → (C)；3 mm ≈ %.1f D' % (mm_per_D, 3 * 2.7))
assert ok(mm_per_D, 1 / 3, 0.04) and ok(3 * 2.7, 8.1)
assert ok(1 / abs(dUdL), 0.37, 0.005)
check_q('physopt-s115b-u8-114-33', 'C')

# ---- K8-2 頂點距離（110 師高 15）----
L, P, d = 0.02424, 61.50, 0.012
Uc = nps / L - P
Fs = 1 / (1 / Uc + d)
print('110 師高 15：n′/L = %.2f、Uc = %.3f、Fs = %.3f D → (C) −7.06' % (nps / L, Uc, Fs))
assert ok(Uc, -6.51, 0.005) and ok(Fs, -7.06, 0.005)
check_q('physopt-s115b-u8-110-15', 'C')
# 例題 K8-2 第 2 題：106 師高 16（physopt-exam-u4-106-vh-16）隱形 +4.00、12 mm → +3.82 → (B)
fs16 = 4 / (1 + 0.012 * 4)
wrong16 = 4 / (1 - 0.012 * 4)          # 反方向公式 → (C) +4.20
print('106 師高 16：Fs = %.3f → (B) +3.82；反方向公式 %.3f → (C) +4.20' % (fs16, wrong16))
assert ok(fs16, 3.82, 0.005) and ok(1 + 0.048, 1.048, 1e-12) and ok(wrong16, 4.20, 0.005)
assert ok(4 - fs16, 0.18, 0.005) and 4 - fs16 < 0.25
check_q('physopt-exam-u4-106-vh-16', 'B')
# 109 師特 9（−8.00 → −8.85、官方 −8.75）算出與官方答案不一致，已不再採用
assert 'physopt-s115b-teacher-u8-5' not in practice_ids(NAME)
# 卡片：精密模型眼角膜後表面為負；全眼直接相加 62.16
assert P2 < 0 and ok(43.05 + 19.11, 62.16)


def c2s(Fc, d=0.012):
    return Fc / (1 + d * Fc)


def s2c(Fs, d=0.012):
    return Fs / (1 - d * Fs)


table = {-4: -4.20, -8: -8.85, -10: -11.36, 4: 3.82, 10: 8.93}
for Fc, want in table.items():
    got = c2s(Fc)
    assert ok(got, want), (Fc, got)
    assert ok(got, 1 / (1 / Fc + 0.012), 1e-9)       # 兩種寫法一樣
    assert ok(s2c(got), Fc, 1e-9)                      # 反換回來
print('頂點距離表：', {k: round(c2s(k), 2) for k in table})
# 「±4 D 以內差不到 0.25 D」（d = 12 mm）
for Fc in (-4, -3, -2, 2, 3, 4):
    assert abs(c2s(Fc) - Fc) < 0.25, Fc
print('±4 D 差值：', round(c2s(-4) + 4, 3), round(4 - c2s(4), 3), '（< 0.25）')
# 審查 05：門檻只在 12 mm 成立；16 mm 時 −4.00 → −4.2735，差 0.2735 > 0.25
assert ok(c2s(-4, 0.016), -4.2735, 0.0001) and abs(c2s(-4, 0.016) + 4) > 0.25
_t = __import__('json').dumps(__import__('_lesson1_common').frag(NAME), ensure_ascii=False)
import re as _re
for m in _re.finditer('±4 D', _t):                 # 每一處「±4 D 門檻」前面都要點明 12 mm
    assert '12 mm' in _t[max(0, m.start() - 20):m.start()], _t[m.start() - 30:m.end() + 10]
for s in ('4.15 mm', '6.57 mm', '+7.91 mm', '−5.76 mm', '+2.53 D', '+3.47 D', '−15.71', 'n′/f₂', '−n/f₁', '從主點量'):
    assert s in _t, s

# 審查 20：國考／老師題例題的題幹與選項和題庫逐字相同
from _lesson1_common import check_orig
for key, qid in (('109 師特 12', 'physopt-s115b-teacher-u7-4'), ('111 師高 34', 'physopt-s115b-teacher-u7-5'),
                 ('112 師高 38', 'physopt-s115b-u8-112-38'), ('114 師高 33', 'physopt-s115b-u8-114-33'),
                 ('110 師高 15', 'physopt-s115b-u8-110-15'), ('106 師高 16', 'physopt-exam-u4-106-vh-16')):
    check_orig(NAME, key, qid)

# ---- 檢核題 ----
# c1：43.05 / 19.11 / 58.64 → C；c2：6.8；c3：1.333、22.22 → A
c4 = 2 * 2.7
c5 = c2s(-10)
print('檢核：C / 6.8 / A / %.1f / %.2f (D) / false' % (c4, c5))
assert ok(c4, 5.4) and ok(c5, -11.36)
assert ok(-c2s(10), -8.93)                                         # 誘答 −8.93 = +10 D 的結果加負號
assert c2s(10) < 10                                                 # 遠視框架較淺 → tf 為 false
check_answers(NAME, ['C', '6.8', 'A', '5.4', 'D', False])

# ---- 實戰 ----
expect = {'physopt-s115b-u7-106-116': 'D', 'physopt-s115b-u7-113-1': 'A',
          'physopt-s115b-u8-106-36': 'B', 'physopt-s115b-u8-109-38': 'C',
          'physopt-s115b-u8-107-134': 'D', 'physopt-s115b-u8-109-136': 'B'}
assert practice_ids(NAME) == list(expect)
for k, v in expect.items():
    check_q(k, v)
# 106 師高 36：正視 22.22 vs −2.50 D 軸性 23.18 → 差 ≈ 0.97 ≈ 1.0 mm（B）
diff36 = (nps / 57.5 - nps / 60) * 1000
assert ok(diff36, 0.97, 0.01)
# 109 師高 38：眼軸 23.22 mm → 約 −2.6 D
assert ok(nps / 0.02322 - 60, -2.59, 0.01)
# 107 師特 34：−8.75 D、10.7 mm → 遠點 12.50 cm → −8 D → 25.6 mm
far = 1 / -8.75 - 0.0107
assert ok(nps / (60 + 1 / far) * 1000, 25.6, 0.05)
# 109 師特 36：−5 D、12 mm → 24.11 mm
far = 1 / -5 - 0.012
assert ok(nps / (60 + 1 / far) * 1000, 24.11, 0.01)

text_scan(NAME)
print('ALL OK')
