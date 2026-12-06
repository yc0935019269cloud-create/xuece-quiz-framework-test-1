# -*- coding: utf-8 -*-
"""final-d.html（期末快速複習：幾何光學回頭考）例題驗算。純標準函式庫。
符號照教材：左負右正、聚散度用公尺（稜鏡偏心距離用公分）。
  薄透鏡：physopt-u3-thinlens.json l1（V = P + U）、l5（U = 1/u）、l5b（焦點邊界）、l6（m = U/V、2F 對稱點）
  厚透鏡：physopt-u4-thicklens.json l2（Pe = P1 + P2 − d̄P1P2）、l2b（Pv = Pe/(1 − d̄P1)、Pf = Pe/(1 − d̄P2)）
  稜鏡：physopt-u5-matrix.json l7（δ = (n − 1)A）、l7b（Z = 100 × 偏移 ÷ 距離）、notes exam-cram prentice（Z = c(cm) × |F|）
執行：python tools/final-exam-qa/verify/final-d.py
"""
import math


def close(a, b, tol):
    return abs(a - b) <= tol


# ---------- s1：老師期中考 第 11 題（physopt-midterm-115-11），官方答案 D ----------
P = 20.0            # D
u = -0.10           # m（凸透鏡前方 10 cm）
O = 20.0            # cm
U = 1 / u
V = U + P
v = 1 / V
m = U / V
I = m * O
f = 1 / P           # m
# 口訣：|u| 與 f、2f 比
zone = '2f' if close(abs(u), 2 * f, 1e-12) else ('>2f' if abs(u) > 2 * f else ('f~2f' if abs(u) > f else '<f'))
print('s1 期中考11  U=%.2f D  V=%+.2f D  v=%+.2f cm  m=%+.2f  I=%+.1f cm  區域=%s  → 採用 D（對側、倒立實像、20 cm）'
      % (U, V, v * 100, m, I, zone))
assert close(U, -10.0, 1e-9) and close(V, 10.0, 1e-9)
assert close(v, 0.10, 1e-12) and v > 0            # 對側（右方）實像
assert close(m, -1.0, 1e-12)                      # 倒立、等大
assert close(abs(I), 20.0, 1e-9)                  # 高度 20 cm
assert zone == '2f'                               # 口訣驗算：物在 2f → 等大
ans_s1 = 'D'
assert ans_s1 == 'D'

# ---------- s2：老師課堂題 單元四 重點 5、7、8（physopt-teacher-u4-5/-7/-8） ----------
P1, P2, db = 16.0, -2.0, 0.00750   # D、D、m（d̄ = d/n）
Pe = P1 + P2 - db * P1 * P2
Pv = Pe / (1 - db * P1)
Pf = Pe / (1 - db * P2)
U1 = -Pf
print('s2 課堂題5/7/8  Pe=%+.4f  Pv=%+.4f  Pf=%+.4f  U1=%+.4f  → 採用 +14.24、+16.18、+14.03、−14.03'
      % (Pe, Pv, Pf, U1))
assert round(Pe, 2) == 14.24
assert round(Pv, 2) == 16.18
assert round(Pf, 2) == 14.03
assert round(U1, 2) == -14.03
# 逐面追跡交叉驗算 Pv（u4 l1b：換距離、扣 d̄、換回來）
V1 = P1 + 0.0
U2 = 1 / (1 / V1 - db)
assert close(P2 + U2, Pv, 1e-9)
# 3D 頁「看動畫」用 n = 1.60、d = 12 mm 舉例 → d̄ = 0.0075 m
assert close(0.012 / 1.60, db, 1e-15)

# ---------- s3 例題 1：老師補考 第 25 題（physopt-midterm-115-makeup-25，原題 110 師高 25），官方答案 B ----------
n, A = 1.6, 8.0
delta = (n - 1) * A
choices = {'A': 12.8, 'B': 4.8, 'C': 2.0, 'D': 0.8}
pick = min(choices, key=lambda k: abs(choices[k] - delta))
print('s3-1 補考25  δ=(n−1)A=%.2f°  → 最接近選項 %s，採用 B' % (delta, pick))
assert close(delta, 4.8, 1e-9) and pick == 'B'
# 精確最小偏向角（對稱光路）：2·arcsin(n·sin(A/2)) − A，頁面寫 ≈ 4.82°
dmin = math.degrees(2 * math.asin(n * math.sin(math.radians(A / 2)))) - A
pick2 = min(choices, key=lambda k: abs(choices[k] - dmin))
print('s3-1 精確最小偏向角=%.4f°（頁面 4.82°）→ 最接近 %s' % (dmin, pick2))
assert round(dmin, 2) == 4.82 and pick2 == 'B'

# ---------- s3 例題 2：106 生特 16（physopt-exam-u5-106-st-16），官方答案 B ----------
F = 4.00            # D
c_cm = 5 / 10       # 光心下移 5 mm → 視軸在光心上方 0.5 cm（稜鏡用公分）
Z = c_cm * abs(F)
base = '下' if F > 0 else '上'   # 正透鏡基底朝光心；視軸在光心上方 → 光心在下 → 基底朝下
print('s3-2 106生特16  Z=c×F=%.2fΔ 基底朝%s  → 採用 B（2Δ 基底朝下）' % (Z, base))
assert close(Z, 2.0, 1e-12) and base == '下'

# ---------- s1 例題 2：老師期中考補考 第 12 題（physopt-midterm-115-makeup-12，原題 109 特考 11），官方答案 C ----------
u2, v2 = -0.20, 0.40     # m
U2b, V2b = 1 / u2, 1 / v2
P2b = V2b - U2b
m2 = U2b / V2b
f2b = 1 / P2b
zone2 = '>2f' if abs(u2) > 2 * f2b else ('f~2f' if abs(u2) > f2b else '<f')
print('s1-2 補考12  U=%.2f V=%+.2f P=%+.2f m=%+.2f f=%.4f m 區域=%s → A 對、實像、放大、倒立 → 錯的是 C' % (U2b, V2b, P2b, m2, f2b, zone2))
assert close(P2b, 7.5, 1e-9)          # A 正確
assert v2 > 0                         # B 實像正確
assert close(m2, -2.0, 1e-9)          # 倒立（C 錯）、放大（D 正確）
assert zone2 == 'f~2f'
# 3D 頁看動畫 u=-20 cm、P=7.5 → v = +40.0 cm、m = −2.00
assert close(100 / (100 / -20 + 7.5), 40.0, 1e-9)

# ---------- s2 例題 2：113 師高 21（physopt-exam-u4-113-vh-21），官方答案 A ----------
p1, p2, nn, PeG = 2.0, 5.0, 1.6, 6.875
dbar = (p1 + p2 - PeG) / (p1 * p2)
d = dbar * nn
ch = {'A': 0.02, 'B': 0.03, 'C': 0.04, 'D': 0.05}
pk = min(ch, key=lambda k: abs(ch[k] - d))
print('s2-2 113師高21  d̄=%.5f m  d=%.4f m → 選項 %s，採用 A（2 cm）' % (dbar, d, pk))
assert close(dbar, 0.0125, 1e-12) and close(d, 0.02, 1e-12) and pk == 'A'
assert close(p1 + p2 - 0.0125 * p1 * p2, 6.875, 1e-12)   # 看動畫 d̄ = 12.5 mm → Pe = +6.875

# ---------- s3 例題 1 補充：4.8° 換稜鏡度 ----------
assert round(100 * math.tan(math.radians(4.8)), 2) == 8.40

# ---------- 頁面格內的教材數字（稜鏡度定義、1° ≈ 1.75Δ） ----------
assert close(100 * 2 / 400, 0.5, 1e-12)            # 4 m 偏 2 cm = 0.5Δ（106 生特 15 的數字，僅頁面說明用）
assert close(100 * math.tan(math.radians(1)), 1.75, 0.01)
# ---------- 原題保真：頁面例題題幹＋選項與題庫逐字相同（老師課堂題 u4-5/7/8 為明示合題，不比對） ----------
import glob, json, os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
BANK = {}
for fp in glob.glob(os.path.join(ROOT, 'content', 'bank', 'physopt', '**', '*.json'), recursive=True):
    dd = json.load(open(fp, encoding='utf-8'))
    for q in dd.get('questions', []):
        BANK[dd['set']['id'] + '-' + str(q.get('n'))] = q
html = open(os.path.join(ROOT, 'lab', 'physopt', 'final-d.html'), encoding='utf-8').read()
paras = re.findall(r'<div class="ex">\s*<h3>.*?</h3>\s*<p>(.*?)</p>', html, re.S)
for qid in ['physopt-midterm-115-11', 'physopt-midterm-115-makeup-12', 'physopt-exam-u4-113-vh-21',
            'physopt-midterm-115-makeup-25', 'physopt-exam-u5-106-st-16']:
    q = BANK[qid]
    want = q['stem'].split('\n\n', 1)[1] + ''.join('（%s）%s' % ('ABCD'[i], c) for i, c in enumerate(q['choices']))
    hit = want in paras
    print('原題逐字 %s：%s' % (qid, '相同' if hit else '不同'))
    assert hit, qid
assert {'physopt-midterm-115-11': 'D', 'physopt-midterm-115-makeup-12': 'C', 'physopt-exam-u4-113-vh-21': 'A',
        'physopt-midterm-115-makeup-25': 'B', 'physopt-exam-u5-106-st-16': 'B'} == \
       {k: BANK[k]['answer'] for k in ['physopt-midterm-115-11', 'physopt-midterm-115-makeup-12',
        'physopt-exam-u4-113-vh-21', 'physopt-midterm-115-makeup-25', 'physopt-exam-u5-106-st-16']}

print('ALL OK')
