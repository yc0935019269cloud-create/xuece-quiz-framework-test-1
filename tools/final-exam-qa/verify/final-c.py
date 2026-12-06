# -*- coding: utf-8 -*-
"""final-c.html（單元十・十二 瞳孔與影像品質）例題與畫面數字驗算。純標準函式庫。
執行：python tools/final-exam-qa/verify/final-c.py
"""
import math, sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

ARCMIN_PER_RAD = 180 / math.pi * 60          # 由 1° = 60′、π rad = 180° 推得（≈ 3438，老師說不用背）


def airy_arcmin(D_mm, lam_nm=550):
    """艾里斑角半徑／瑞利最小分辨角 θ = 1.22 λ / D（全部換成公尺）"""
    return 1.22 * (lam_nm * 1e-9) / (D_mm * 1e-3) * ARCMIN_PER_RAD


def show(code, val, ans):
    print(f'{code}: 算出 {val} → 採用答案 {ans}')


# ---------- s1 例題：107 師特 37（老師課堂題；題庫 physopt-s115c-teacher-u12-2，官方答案 B）----------
th = airy_arcmin(3, 550)
choices = {'A': 0.63, 'B': 0.77, 'C': 1.83, 'D': 2.23}
best = min(choices, key=lambda k: abs(choices[k] - th))
assert abs(th - 0.77) < 0.005 and best == 'B', th
# 錯誤選項 0.63 = 漏乘 1.22
assert abs(550e-9 / 3e-3 * ARCMIN_PER_RAD - 0.63) < 0.005
show('s1 107師特37', f'θ = {th:.4f}′', '(B) 0.77 分角')
# 畫面：sep 0.77′ 時 ratio ≈ 1（剛好在第一暗環）
assert abs(0.77 / th - 1) < 0.02

# ---------- s2 例題：108 師高視光 11（老師課堂題；題庫 physopt-s115c-teacher-u12-5，官方答案 B）----------
row, a, b = 0.9, 3, 1
val = row - (a + b) * 0.02
# 另一種算法：讀對總字數（1.0、0.9 兩行 10 個＋4 個），(最上行 1.0 + 0.1) − 0.02 × 總字數
val2 = (1.0 + 0.1) - 0.02 * (2 * 5 + a + b)
assert abs(val - 0.82) < 1e-9 and abs(val2 - 0.82) < 1e-9
show('s2 108師高視光11', f'{row} − {a + b}×0.02 = {val:.2f}（總字數法 {val2:.2f}）', '(B) 0.82')


def logmar_score(rows):
    """rows：[(行值, 讀對字數)] 由大字到小字，每行 5 字。
    通則 1：從頂行起「連續每行全對」的最後一行 − 0.02 × 之後讀對的字數；
    通則 2：（首行 + 0.1）− 0.02 × 全部讀對字數。兩者必須相同。"""
    k = 0
    while k < len(rows) and rows[k][1] == 5:
        k += 1
    assert k >= 1
    s1 = rows[k - 1][0] - 0.02 * sum(c for _, c in rows[k:])
    s2 = rows[0][0] + 0.1 - 0.02 * sum(c for _, c in rows)
    assert abs(s1 - s2) < 1e-9, (s1, s2)
    return s1


# 108 師高視光 11（假設表從 1.0 起；題目說 0.9 及更大全對）
v108 = logmar_score([(1.0, 5), (0.9, 5), (0.8, 3), (0.7, 1)])
assert abs(v108 - 0.82) < 1e-9
show('s2 通則 108師高視光11', f'{v108:.2f}', '(B) 0.82')
# 111 師高視光 2（physopt-s115c-optq-111 n2，官方答案 A 0.38）：0.6 行錯 1、0.5 行又全對 → 不能從 0.5 起算
t111 = [(1.0, 5), (0.9, 5), (0.8, 5), (0.7, 5), (0.6, 4), (0.5, 5), (0.4, 4), (0.3, 3), (0.2, 0), (0.1, 0), (0.0, 0)]
v111 = logmar_score(t111)
assert abs(v111 - 0.38) < 1e-9
wrong = 0.5 - 0.02 * (4 + 3)          # 錯誤起算（從「最後一個全對」的 0.5 行）
assert abs(wrong - 0.36) < 1e-9 and abs(wrong - 0.38) > 0.01
show('s2 通則 111師高視光2', f'0.7 − 16×0.02 = 1.1 − 36×0.02 = {v111:.2f}（錯從 0.5 起算得 {wrong:.2f}）', '(A) 0.38')
# 每字 0.02：一行差 0.1、一行 5 字
assert abs(0.1 / 5 - 0.02) < 1e-12
# 畫面換算（s2 第 2 步）：MAR 1′ → 6/6、20/20、小數 1.0、logMAR 0；MAR 2′ → 6/12、0.5、logMAR 0.30；MAR 5′ → 6/30、0.2、0.70
for mar, s6, dec, lg in [(1, 6, 1.0, 0.0), (2, 12, 0.5, 0.30), (5, 30, 0.2, 0.70), (10, 60, 0.1, 1.0)]:
    assert abs(6 * mar - s6) < 1e-9 and abs(1 / mar - dec) < 1e-9 and abs(math.log10(mar) - lg) < 0.005
# E 視標：整字 5′、筆畫 1′（教材 physopt-u12-quality l5「MAR 與 Snellen 的定義」）
print('s2 換算表（MAR 1/2/5/10′）OK')

# ---------- s3 例題：113 師高視光 3（老師課堂題；題庫 physopt-s115c-teacher-u12-6，官方答案 B）----------
f = 30
period = 60 / f          # 一週期（一亮一暗）幾分角
mar = period / 2         # 一條紋 = MAR
snellen_den = 20 * mar
assert period == 2 and mar == 1 and snellen_den == 20
show('s3 113師高視光3', f'一週期 {period}′、MAR {mar}′ → 20/{snellen_den:g}', '(B) 20/20')
# 必背：視力 1.0 = 30 cpd、2.0 = 60 cpd（cpd = 30 × 小數視力）
for dec, cpd in [(1.0, 30), (2.0, 60), (0.5, 15)]:
    assert abs(60 / (2 * (1 / dec)) - cpd) < 1e-9
print('s3 1.0=30 cpd、2.0=60 cpd OK')

# ---------- s4 例題：110 生普 5（題庫 physopt-s115b-u10-110-205，官方答案 C）----------
# 觀念題：θ = 1.22 λ/D，D 在分母 → 瞳孔變小，艾里斑變大 → (C)「會變小」錯。
# 依據：content/learn/physopt/physopt-u12-quality.json l2「艾里斑長什麼樣子」、l3「瞳孔多大最清楚？」
th15, th3 = airy_arcmin(1.5), airy_arcmin(3)
assert th15 > th3 and abs(th15 - 1.54) < 0.005 and abs(th15 / th3 - 2) < 1e-9
assert th15 > 1.0          # (D) 1.5 mm 時 θ ≈ 1.54′ > 1′，解析度受限 → (D) 敘述正確
show('s4 110生普5', f'1.5 mm θ = {th15:.4f}′（3 mm 的 {th15 / th3:.1f} 倍）', '(C)')
# 最佳瞳孔 2.5～3.0 mm（K10-1／K12-9；教材 l3「瞳孔多大最清楚？」）——畫面判讀區間
for D, want in [(1.5, '小'), (2.5, '佳'), (3.0, '佳'), (4.0, '大')]:
    got = '小' if D < 2.5 else ('佳' if D <= 3.0 else '大')
    assert got == want

# ---------- s5 例題：109 師高視光 7（老師課堂題；題庫 physopt-s115c-teacher-u12-9，官方答案 C）----------
# 觀念題，依據：physopt-u12-quality.json l8「三型對比敏感度損失」：
#   第一型＝只有高頻下降（屈光不正未矯正、弱視）；第二型＝所有頻率（白內障、角膜水腫）；
#   第三型＝中、低頻下降、視力表常正常（青光眼、視神經炎、多發性硬化）。
types = {1: ('高', '屈光不正、弱視'), 2: ('全', '白內障、角膜水腫'), 3: ('中低', '青光眼、視神經炎、多發性硬化')}
opt = {'A': (1, '全'), 'B': (2, '低'), 'C': (3, '中低'), 'D': (4, '高')}
correct = [k for k, (t, band) in opt.items() if t in types and types[t][0] == band]
assert correct == ['C'], correct
show('s5 109師高視光7', '只有 (C) 第三型＝中低頻下降、視力通常正常', '(C)')

# ================= 第二輪：每格第 2 題 =================

# ---------- s1 例題 2：106 師高（花東補考）26（老師課堂題；physopt-s115c-teacher-u12-1，官方答案 B）----------
# 觀念題：θ = 1.22 λ/D；視網膜上大小 ≈ f·θ。依據：physopt-u12-quality.json l2「艾里斑長什麼樣子」與 l2 例題。
base = airy_arcmin(3, 550)
assert airy_arcmin(3, 450) < base           # (A) 波長變短 → 變小 → A 錯
assert airy_arcmin(2, 550) > base           # (B) 瞳孔變小 → 變大 → B 對
f1, f2 = 17e-3, 15e-3                       # (C) 焦距變小 → f·θ 變小 → C 錯
assert f2 * base < f1 * base
# (D) 艾里斑中央為亮盤 → D 錯
show('s1-2 106師高花東26', '只有 (B) 瞳孔越小艾里斑越大', '(B)')

# ---------- s2 例題 2：112 師高 33（老師課堂題；physopt-s115c-teacher-u12-4／physopt-s115c-u12-112-33，官方答案 B）----------
dec = 6 / 30
mar = 1 / dec
lg = math.log10(mar)
assert abs(dec - 0.2) < 1e-12 and abs(mar - 5.0) < 1e-9 and abs(round(lg, 1) - 0.7) < 1e-9
opts = {'A': (0.2, 5.0, 0.3), 'B': (0.2, 5.0, 0.7), 'C': (0.2, 0.2, 0.7), 'D': (5.0, 0.2, 0.7)}
pick = [k for k, v in opts.items() if abs(v[0] - dec) < 1e-9 and abs(v[1] - mar) < 1e-9 and abs(v[2] - round(lg, 1)) < 1e-9]
assert pick == ['B'], pick
assert abs(5 / 60 - 0.0833) < 0.0001        # 5′ = 0.083°
show('s2-2 112師高33', f'小數 {dec:.2f}、MAR {mar:.1f}′、logMAR {lg:.3f}', '(B) 0.2、5.0、0.7')
# 看動畫 {"step":2,"mar":5} → 畫面：小數 0.20、Snellen 6/30、logMAR +0.70
assert abs(6 * 5 - 30) < 1e-9 and abs(1 / 5 - 0.20) < 1e-9 and abs(math.log10(5) - 0.70) < 0.005

# ---------- s3 例題 2：107 師特視光 3（s114-optometry-exam107-u01-vt-op-3，官方答案 D）----------
v = {1: 20 / 30, 2: 0.8, 3: 1 / (10 ** 0.2), 4: 15 / 30}
order = sorted(v, key=lambda k: v[k])            # 由差到好
assert order == [4, 3, 1, 2], order
assert abs(v[3] - 0.63) < 0.005 and abs(v[1] - 0.667) < 0.001 and v[4] == 0.5
show('s3-2 107師特視光3', ' < '.join(f'{k}:{v[k]:.3f}' for k in order), '(D) ④<③<①<②')
# 看動畫 {"f":15} → 一週期 4′、MAR 2′、小數 0.50、20/40
assert 60 / 15 == 4 and 4 / 2 == 2 and 20 * 2 == 40

# ---------- s4 例題 2：自編題（PSF／MTF／截止頻率名詞），答案 B ----------
# 觀念題，依據：physopt-u12-quality.json l6「PSF：一個點光源在視網膜上的光分布」、
#   l7「MTF：眼睛把對比『打折』」（MTF＝影像對比÷物體對比；MTF＝0 為截止頻率）、l8（CSF＝各頻率對比敏感度）。
defs = {'PSF': '一點的光分布', 'MTF': '影像對比÷物體對比', 'CSF': '各頻率對比敏感度'}
stmt = {'A': ('PSF', '影像對比÷物體對比'), 'C': ('MTF', '點擴散函數'), 'D': ('PSF', '各頻率對比敏感度')}
assert all(defs[k] != d for k, d in stmt.values())   # A、C、D 都錯 → 只剩 B（MTF=0 的頻率＝截止頻率）
show('s4-2 自編', 'A、C、D 名詞配錯，B 對', '(B)')

# ---------- s5 例題 2：112 師高視光 6（physopt-s115c-optq-112-6，官方答案 C）----------
# 觀念題，依據：physopt-u12-quality.json l8「Pelli–Robson 對比敏感度表」：1 m、8 行×每行 2 組＝16 組、每組降 0.15 log、
#   範圍 0.00～2.25、字全部一樣大、Sloan 字體、主要測低空間頻率。(C)「視標由上而下變小」→ 錯。
groups = 8 * 2
assert abs((groups - 1) * 0.15 - 2.25) < 1e-9
# 審查 17：閾值 10^-2.25 → 敏感度 10^+2.25；log 敏感度 = +2.25，log 閾值才是 −2.25（B 原題名詞與負號不一致）
thr = 10 ** -2.25
assert abs(math.log10(1 / thr) - 2.25) < 1e-9 and abs(math.log10(thr) + 2.25) < 1e-9
show('s5-2 112師高視光6', f'{groups} 組 → 範圍 {(groups - 1) * 0.15:.2f} log；字同大 → (C) 錯', '(C)')

# ---------- s1 瑞利判準以下仍有凹陷（審查 15）：兩個等亮艾里圖案相加，取中點相對峰值 ----------
def j1(x):
    # 貝索函數 J1 的級數（x 小於 20 收斂良好）
    t, s_, k = x / 2, 0.0, 0
    term = t
    while k < 80:
        s_ += term
        k += 1
        term *= -(t * t) / (k * (k + 1))
    return s_


def airyI(v):
    return 1.0 if v == 0 else (2 * j1(v) / v) ** 2


def dip(ratio):
    """兩點相隔 = ratio × 艾里斑角半徑；回傳中點相對最高點的凹陷比例。v 以第一暗環 3.8317 為單位。"""
    a = 3.8317 * ratio / 2
    xs = [i / 400 * 3 * a for i in range(401)]
    prof = [airyI(abs(x - a)) + airyI(abs(x + a)) for x in xs]
    return 1 - prof[0] / max(prof)


d_r = dip(1.0)
assert abs(d_r - 0.265) < 0.01, d_r                # 瑞利判準：中間凹約 26%
th3 = airy_arcmin(3)
d_072 = dip(0.72 / th3)
assert 0.10 < d_072 < 0.20 and abs(th3 - 0.76891) < 1e-4, (d_072, th3)   # 0.72′ < 0.769′ 仍凹約 16%
show('s1 瑞利以下', f'瑞利凹 {d_r*100:.1f}%；0.72′ 時凹 {d_072*100:.1f}%（未達判準但還沒糊成一點）', '頁面寫「凹陷變淺、未達瑞利判準」')

# ---------- 例題原題逐字比對（審查 20）：題幹與選項必須與題庫一字不差 ----------
import json, re, html as _html, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))


def bank_q(rel, sid, n):
    d = json.load(open(os.path.join(ROOT, rel), encoding='utf-8'))
    assert d['set']['id'] == sid
    q = [q for q in d['questions'] if str(q['n']) == str(n)][0]
    stem = q['stem'] if isinstance(q['stem'], str) else chr(10).join(q['stem'])
    lines = stem.split(chr(10))
    while lines and (lines[0].startswith('【') or not lines[0].strip()):
        lines.pop(0)
    body = chr(10).join(lines).strip()
    return body + ''.join(('　' if i else '') + '(' + 'ABCD'[i] + ') ' + c for i, c in enumerate(q['choices'])), q['answer']


page = open(os.path.join(ROOT, 'lab', 'physopt', 'final-c.html'), encoding='utf-8').read()
exs = re.findall(r'<div class="ex">\s*<h3>(.*?)</h3>\s*<p>(.*?)</p>.*?<p class="ans">(.*?)</p>', page, re.S)
T12 = ('content/bank/physopt/s115c/teacher-u12.json', 'physopt-s115c-teacher-u12')
EXPECT = [  # 依頁面順序；None＝自編題
    (T12 + (2,), 'B'), (T12 + (1,), 'B'), (T12 + (5,), 'B'), (T12 + (4,), 'B'),
    (T12 + (6,), 'B'), (('content/bank/optometry/semester114/exam-u01-u03/s114-optometry-exam107-u01.json', 's114-optometry-exam107-u01', 'vt-op-3'), 'D'),
    (('content/bank/physopt/s115b/physopt-s115b-u10-110.json', 'physopt-s115b-u10-110', 205), 'C'), (None, 'B'),
    (T12 + (9,), 'C'), (('content/bank/physopt/s115c/physopt-s115c-optq-112.json', 'physopt-s115c-optq-112', 6), 'C'),
]
assert len(exs) == len(EXPECT), len(exs)
for (h3, stem_html, ans_html), (ref, ans) in zip(exs, EXPECT):
    shown = _html.unescape(re.sub(r'<[^>]+>', '', stem_html)).strip()
    got_ans = re.search(r'\(([ABCD])\)', ans_html).group(1)
    assert got_ans == ans, (h3, got_ans, ans)
    if ref is None:
        continue
    want, bank_ans = bank_q(*ref)
    assert bank_ans == ans, (h3, bank_ans)
    assert shown == want, (h3, shown, want)
print('例題原題逐字比對 9 題＋自編 1 題 OK')

print('ALL OK')
