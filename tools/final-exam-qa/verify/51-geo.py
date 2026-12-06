# -*- coding: utf-8 -*-
"""51-geo.json（l7 幾何光學回頭考）驗算：純標準函式庫。
單位：聚散度、屈光力用公尺；稜鏡度與 Prentice 的 h 用公分（G5）。
"""
import glob
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = os.path.join(ROOT, 'tools', 'final-exam-qa', 'src', '51-geo.json')


def show(tag, val, ans):
    print(f'{tag}: 算出 {val} ／ 採用 {ans}')


def near(a, b, tol=1e-6):
    return abs(a - b) <= tol


# ---------- 例題 ----------
# E1 老師期中考 第 12 題（physopt-midterm-115-12，官方 C −9 cm）
U = 1 / -0.18
V = 1 / -0.06
P = V - U
f2_cm = 100 / P
assert near(round(U, 2), -5.56) and near(round(V, 2), -16.67) and near(round(P, 2), -11.11)
assert near(f2_cm, -9.0, 1e-9)
show('E1 期中12 f₂(cm)', round(f2_cm, 4), 'C −9 cm')

# E2 老師期中考補考 第 12 題（physopt-midterm-115-makeup-12，官方 C）
U = 1 / -0.20
V = 1 / 0.40
P = V - U
m = U / V
f_cm = 100 / P
assert near(P, 7.5) and near(m, -2.0)
assert f_cm < 20 < 2 * f_cm          # 物在 f～2f：實、倒、放大
assert m < 0                          # 倒立 → C「直立」錯
show('E2 補考12 P,m,f', (P, m, round(f_cm, 2)), 'C（直立像為錯）')

# E3 老師期中考 第 25 題（physopt-midterm-115-25，官方 D 12.50°）
d = (1.50 - 1) * 25
assert near(d, 12.5)
show('E3 期中25 δ', d, 'D 12.50°')

# E4 108 師特 29（physopt-exam-u5-108-vt-29，官方 C 7.5Δ）
Z = 100 * 30 / 400
assert near(Z, 7.5)
show('E4 108師特29 Z', Z, 'C 7.5Δ')

# E5 106 師特 24（physopt-exam-u5-106-vt-24，官方 C 2.4Δ 基底朝上）
Z = 3.00 * 0.8
assert near(Z, 2.4)
# 正鏡片基底朝光心；視線在光心下方 → 光心在上 → 基底朝上（依 physopt-u5-matrix notes prentice：正鏡基底朝光學中心）
show('E5 106師特24 Z', Z, 'C 2.4Δ 基底朝上')

# E6 老師期中考補考 第 20 題（physopt-midterm-115-makeup-20，官方 D +5.20 D）
P1, P2, dd, n = 8.0, -3.0, 0.005, 1.6
db = dd / n
Pe = P1 + P2 - db * P1 * P2
Pv = Pe / (1 - db * P1)
Pv_alt = P2 + P1 / (1 - db * P1)       # 題庫詳解寫法，應相同
assert near(db, 0.003125) and near(Pe, 5.075) and near(Pv, Pv_alt)
opts = {'A': 4.60, 'B': 4.80, 'C': 5.00, 'D': 5.20}
best = min(opts, key=lambda k: abs(opts[k] - Pv))
assert best == 'D' and abs(Pv - 5.20) < 0.01
show('E6 補考20 Pv', round(Pv, 4), 'D +5.20 D')

# 誘答（補考 20）：另一種寫法分母正負號弄反 → −3 + 8/1.025 ≈ 4.80
assert near(round(P2 + P1 / (1 + db * P1), 2), 4.80)

# ---------- 第二輪新增例題 ----------
# E7 老師期中考補考 第 11 題（physopt-midterm-115-makeup-11，官方 D 對側 30 cm）
U = 1 / -0.20
V = U + 10.0
v_cm = 100 / V
m = U / V
assert near(U, -5.0) and near(V, 5.0) and near(v_cm, 20.0) and near(m, -1.0)
assert near(abs(m) * 30, 30.0) and v_cm > 0          # 對側、高 30 cm
show('E7 補考11 V,v,m,像高', (V, v_cm, m, abs(m) * 30), 'D 對側 30 cm')

# E8 109 師高 26（physopt-exam-u3-109-vh-26，官方 D）
P = 20.0
f_cm = 100 / P
res = {}
for k, ucm in {'A': 3, 'B': 8, 'C': 10, 'D': 12}.items():
    U = 1 / (-ucm / 100)
    V = U + P
    res[k] = (round(V, 2), round(U / V, 3))
assert near(f_cm, 5.0)
assert res['A'][0] < 0 and res['A'][1] > 1            # 虛像、正立放大
assert res['B'][0] > 0 and res['B'][1] < -1           # 實像、倒立放大
assert near(res['C'][1], -1.0)                        # 倒立等大
assert res['D'][0] > 0 and -1 < res['D'][1] < 0       # 倒立縮小 → D「放大」錯
assert near(res['D'][0], 11.67) and near(res['D'][1], -0.714)
show('E8 109師高26 (V,m)', res, 'D（12 cm 應為縮小）')

# E9 老師期中考 第 19 題（physopt-midterm-115-19，官方 A −5.80 D）
n = 30 / 15
P1, P2, db = 4.0, -10.0, 0.004 / n
Pe = P1 + P2 - db * P1 * P2
Pf = Pe / (1 - db * P2)
Pf_alt = P1 + P2 / (1 - db * P2)                      # 題庫詳解寫法，應相同
assert near(n, 2.0) and near(db, 0.002) and near(Pe, -5.92) and near(Pf, Pf_alt)
opts = {'A': -5.80, 'B': -5.90, 'C': -6.00, 'D': -6.20}
best = min(opts, key=lambda k: abs(opts[k] - Pf))
assert best == 'A' and abs(Pf + 5.80) < 0.01
assert near(round(P1 + P2 / (1 + db * P2), 2), -6.20)  # 誘答：分母正負號弄反
show('E9 期中19 Pf', round(Pf, 4), 'A −5.80 D')

# ---------- 檢核題 ----------
# C1 +4 D、實物前 50 cm → V=+2、像後 50 cm（選項 index 1）
U = 1 / -0.50
V = U + 4.0
v_cm = 100 / V
assert near(V, 2.0) and near(v_cm, 50.0)
assert near(round(1 / -50 + 4, 2), 3.98)   # 誘答：公分直接代
show('C1 V,v', (V, v_cm), 'index1 V=+2.00 D，像在後 50 cm')

# C2 +5 D、物 50 cm → 2f 外：倒立縮小實像（index 3）
U = 1 / -0.50
V = U + 5.0
m = U / V
assert V > 0 and m < 0 and abs(m) < 1 and 50 > 2 * 20
show('C2 V,m', (V, round(m, 3)), 'index3 倒立縮小實像')

# C3 n=1.60、A=5° → 3.0°（index 0）
d = (1.60 - 1) * 5
assert near(d, 3.0)
assert near(round(5 / 1.60, 1), 3.1) and near(1.60 * 5, 8.0)  # 誘答
show('C3 δ', d, 'index0 3.0°')

# C4 5 m 外偏 10 cm → 2Δ（fill）
Z = 100 * 10 / 500
assert near(Z, 2.0)
show('C4 Z', Z, '2')

# C5 −5 D、光心下方 6 mm → 3Δ 基底朝下（index 2）
Z = 5.0 * 0.6
assert near(Z, 3.0)
# 負鏡片基底朝邊緣（離開光心），視線在光心下方 → 基底朝下（physopt-u5-matrix notes prentice）
show('C5 Z', Z, 'index2 3Δ 基底朝下')

# C6 P1=+10、P2=−2、d=6 mm、n=1.5 → Pv≈+8.42（index 1）
P1, P2, db = 10.0, -2.0, 0.006 / 1.5
Pe = P1 + P2 - db * P1 * P2
Pv = Pe / (1 - db * P1)
Pf = Pe / (1 - db * P2)
assert near(Pe, 8.08) and near(round(Pv, 2), 8.42) and near(round(Pf, 2), 8.02)
show('C6 Pe,Pv,Pf', (round(Pe, 4), round(Pv, 4), round(Pf, 4)), 'index1 +8.42 D')

# ---------- 片段 JSON 內容對照 ----------
lessons = json.load(io.open(SRC, encoding='utf-8'))
checks = [s for s in lessons[0]['steps'] if s['type'] == 'check']
expect = [1, 3, 0, None, 2, 1]
for s, e in zip(checks, expect):
    if e is None:
        assert '2' in s['answer']
    else:
        assert s['answer'] == e, (s['q'], s['answer'], e)
assert len(checks) == len(expect)
print('檢核題答案索引與驗算一致')
exs = [s['title'] for s in lessons[0]['steps'] if s['type'] == 'example']
assert len(exs) == 9, exs   # R1×2、R2×2、R3×3、R4×2
print('例題數', len(exs))

# ---------- practice qids：存在、官方答案、無答案疑義 ----------
want = {
    'physopt-midterm-115-11': 'D',
    'physopt-midterm-115-makeup-25': 'B',
    'physopt-exam-u5-106-vt-26': 'C',
    'physopt-exam-u5-112-sp-5': 'D',
    'physopt-exam-u5-110-vh-27': 'A',
    'physopt-midterm-115-17': 'B',
    # 例題來源
    'physopt-midterm-115-12': 'C',
    'physopt-midterm-115-makeup-12': 'C',
    'physopt-midterm-115-25': 'D',
    'physopt-exam-u5-108-vt-29': 'C',
    'physopt-exam-u5-106-vt-24': 'C',
    'physopt-midterm-115-makeup-20': 'D',
    'physopt-midterm-115-makeup-11': 'D',
    'physopt-exam-u3-109-vh-26': 'D',
    'physopt-midterm-115-19': 'A',
}
found = {}
for f in glob.glob(os.path.join(ROOT, 'content', 'bank', 'physopt', '**', '*.json'), recursive=True):
    data = json.load(io.open(f, encoding='utf-8'))
    sid = data['set']['id']
    for q in data.get('questions', []):
        qid = q.get('id') or f"{sid}-{q['n']}"
        if qid in want:
            ex = q.get('explain', '')
            ex = '\n'.join(ex) if isinstance(ex, list) else str(ex)
            found[qid] = (q.get('answer'), '答案疑義' in ex or '答案疑義' in q.get('stem', ''))
for qid, ans in want.items():
    assert qid in found, f'{qid} 不存在'
    assert found[qid][0] == ans, (qid, found[qid][0], ans)
    assert not found[qid][1], f'{qid} 有答案疑義'
    show(f'qid {qid}', found[qid][0], ans)

# 練習題數值重算
assert near(100 * 9 / 300, 3.0)                       # 106 師特 26 → C 3Δ
assert near(round(6 * 10 / (10 + 2.5), 2), 4.80)      # 112 生普 5 → D 4.80Δ BD
assert near(0.5 * 8, 4.0)                             # 110 師高 27 → A 相同
assert near((1.6 - 1) * 8, 4.8)                       # 補考 25 → B 4.8°
# 期中 17 → B ②>③>①（t/n = 0.003/1.5 = 0.002 m）
pv ={k: b + a / (1 - 0.002 * a) for k, (a, b) in {'1': (3, 10), '2': (15, -2), '3': (13, 0)}.items()}
assert pv['2'] > pv['3'] > pv['1']
U = 1 / -0.10; V = U + 20; assert near(U / V, -1.0)   # 期中 11 → D 倒立等大實像

# ---------- 原題保真（審查第 20 筆）：具名出處的例題，題幹與選項和題庫逐字相同（只忽略空白） ----------
def _fidelity(src_name, mapping):
    import re as _re
    _bank = {}
    for _f in glob.glob(os.path.join(ROOT, 'content', 'bank', '**', '*.json'), recursive=True):
        try:
            _d = json.load(io.open(_f, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(_d, dict) or 'questions' not in _d:
            continue
        for _q in _d['questions']:
            _bank[_q.get('id') or f"{_d['set']['id']}-{_q.get('n')}"] = _q
    _norm = lambda s: _re.sub(r'\s+', '', s or '')
    _steps = json.load(io.open(os.path.join(ROOT, 'tools', 'final-exam-qa', 'src', src_name), encoding='utf-8'))[0]['steps']
    for _i, _qid in mapping.items():
        _s = _steps[_i - 1]
        assert _s['type'] == 'example', (_i, _s['type'])
        _q = _bank[_qid]
        _raw = _q['stem']
        if isinstance(_raw, list):
            # 題庫橫式表格（12 欄）在課程裡轉成直式 2 欄（表格 ≤4 欄規則）：逐格內容必須相同
            _tab = [[c.strip() for c in l.strip().strip('|').split('|')] for l in _raw if l.strip().startswith('|') and '---' not in l]
            for _a, _b in zip(*_tab):
                assert _norm(f'| {_a} | {_b} |') in _norm(_steps[_i - 1]['problem']), ('表格不同', _i, _qid, _a, _b)
            _raw = chr(10).join(l for l in _raw if not l.strip().startswith('|'))
        _stem = _re.sub(r'^【[^】]*】', '', _raw.strip())
        _stem = _re.sub(r'（原題：[^）]*）\s*$', '', _stem.strip())
        _P = _norm(_s['problem'])
        assert _norm(_stem) in _P, ('題幹不同', _i, _qid)
        for _k, _c in enumerate(_q['choices']):
            _L = 'ABCDE'[_k]
            assert _norm(f'({_L}) {_c}') in _P or _norm(f'（{_L}）{_c}') in _P, ('選項不同', _i, _qid, _c)
        assert _q['answer'] in _s['answer'], ('答案不同', _i, _qid)
        print(f'保真 第 {_i} 步 {_qid}: 題幹選項逐字相同，答案 {_q["answer"]}')

_fidelity('51-geo.json', {
    4: 'physopt-midterm-115-12', 5: 'physopt-midterm-115-makeup-11', 8: 'physopt-midterm-115-makeup-12',
    9: 'physopt-exam-u3-109-vh-26', 12: 'physopt-midterm-115-25', 13: 'physopt-exam-u5-108-vt-29',
    15: 'physopt-exam-u5-106-vt-24', 20: 'physopt-midterm-115-makeup-20', 21: 'physopt-midterm-115-19'})

# ---------- 審查修正（第 18、25 筆） ----------
import math as _m
# 18：期中 25 薄稜鏡近似 12.50°（選 D）；精確最小偏向角 2·asin(n·sin(A/2)) − A
_dmin = 2 * _m.degrees(_m.asin(1.50 * _m.sin(_m.radians(12.5)))) - 25
assert near(_dmin, 12.89, 0.005) and near((1.50 - 1) * 25, 12.50)
show('審查18 精確最小偏向角', round(_dmin, 4), '約 12.89°（題目採近似 12.50°，D）')
# 25：P₁ 變大 Pv 不一定變大（d̄ = 0.002 m，P₁+P₂ 同為 +5 D）：直接代 Pv = P₂ + P₁/(1 − d̄P₁)
_pv = lambda p1, p2, db=0.002: p2 + p1 / (1 - db * p1)
assert near(_pv(-5, 10), 5.0495, 5e-5) and near(_pv(0, 5), 5.0, 1e-12) and _pv(0, 5) < _pv(-5, 10)
# 兩種寫法相等（補考 20）
_db = 0.005 / 1.6
assert near(_pv(8, -3, _db), (8 - 3 - _db * 8 * -3) / (1 - _db * 8), 1e-12)
show('審查25 Pv 反例', (round(_pv(-5, 10), 4), _pv(0, 5)), '前表面變大 Pv 反而變小，故改為直接代公式')

print('ALL OK')
