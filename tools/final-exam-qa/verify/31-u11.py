# -*- coding: utf-8 -*-
"""驗算 tools/final-exam-qa/src/31-u11.json（課 l5 單元十一：眼球像差）。
純標準函式庫。每題一個 assert；全部通過印 ALL OK。
觀念題依據：content/learn/physopt/physopt-u11-aberration.json
  - K11-2 色弱可做紅綠測試：l3 第 6 步卡片「紅綠測試怎麼做、誰可以做」
  - K11-3 五種 Seidel、眼鏡三種／眼睛兩種：l1 第 4 步、l6 第 5 步
  - K11-4 雷射後球面像差增加：l4 第 5 步
  - K11-5 Zernike 低階／高階、Hartmann–Shack：l7 第 2、4 步
"""
import io, json, glob, os, sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))


def near(x, y, tol):
    return abs(x - y) <= tol


def nearest(val, opts):
    return min(range(len(opts)), key=lambda i: abs(opts[i] - val))


def show(tag, val, ans):
    print(f'{tag}: 算出 {val} ／ 採用答案 {ans}')


LET = 'ABCDE'

# ---------- 例題 ----------
# 112 生普 10（physopt-s115b-u6b-112-210）官方 A：58.11 及 0.17 D
nu = (1.523 - 1) / (1.530 - 1.521)
lca = 10.00 / nu
assert near(nu, 58.11, 0.005) and near(lca, 0.17, 0.005)
show('例題 112 生普 10', f'nu={nu:.3f}, LCA={lca:.4f} D', 'A 58.11 及 0.17 D')

# 113 師高 6（physopt-s115b-u6b-113-6）官方 D：0.02Δ；選項 2／1.2／0.2／0.02
nu = 0.5 / (1.50460 - 1.49598)
h = 1.2 / 10  # mm → cm
Z = 10.00 * h
tca = Z / nu
opts = [2, 1.2, 0.2, 0.02]
assert near(Z, 1.2, 1e-9) and LET[nearest(tca, opts)] == 'D'
# 陷阱：h 大 10 倍、100 倍
assert near(10 * 1.2 / nu, 0.2, 0.01) and near(10 * 12 / nu, 2, 0.1)
show('例題 113 師高 6', f'nu={nu:.2f}, Z={Z:.2f}Δ, TCA={tca:.4f}Δ', 'D 0.02Δ')

# 107 師高 45（physopt-s115c-teacher-u11-2）官方 A：0.28Δ
Z = 7.00 * 1.2
tca = Z / 30
assert near(Z, 8.4, 1e-9) and LET[nearest(tca, [0.28, 5.14, 12.83, 17.5])] == 'A' and near(tca, 0.28, 0.0005)
show('例題 107 師高 45', f'Z={Z:.2f}Δ, TCA={tca:.4f}Δ', 'A 0.28Δ')

# ---------- 檢核題 ----------
# C1 自編：r1=+0.20 m, r2=-0.20 m, nd 1.500, nF 1.508, nC 1.498 → LCA 0.10 D（B）
P = (1.500 - 1) * (1 / 0.20 - 1 / (-0.20))
nu = 0.500 / (1.508 - 1.498)
lca = P / nu
assert near(P, 5.00, 1e-9) and near(nu, 50, 1e-6) and near(lca, 0.10, 1e-6)
P_cm = (1.500 - 1) * (1 / 20 - 1 / (-20))  # 誘答：r 用公分
assert near(P_cm / nu, 0.001, 1e-9)
assert LET[nearest(lca, [0.001, 0.10, 5.00, 50])] == 'B'
show('檢核 C1（自編）', f'P={P:.2f} D, nu={nu:.1f}, LCA={lca:.3f} D', 'B 0.10 D')

# C2 自編：-8.00 D, nd 1.600, nF 1.612, nC 1.592, h 6 mm → 0.16Δ（D）
nu = 0.600 / (1.612 - 1.592)
Z = 8.00 * 0.6
tca = Z / nu
assert near(nu, 30, 1e-6) and near(Z, 4.8, 1e-9) and near(tca, 0.16, 1e-9)
assert near(8 * 6 / nu, 1.6, 1e-9) and near(8 * 0.006 / nu, 0.0016, 1e-12)
assert LET[nearest(tca, [4.8, 1.6, 0.0016, 0.16])] == 'D'
show('檢核 C2（自編）', f'nu={nu:.1f}, Z={Z:.2f}Δ, TCA={tca:.3f}Δ', 'D 0.16Δ')

# C3（A 色弱可做）、C4（BDE 配鏡三種）、C5（C 眼睛兩種）、C6（D 雷射球面像差增加）、
# C7（C 散光 2 階低階）、C8（true Hartmann–Shack）：觀念題，依據見檔頭。

# ---------- 實戰計算題 ----------
# 106 師特 29（physopt-s115b-u6b-106-129）官方 C：+10, nu 40, 10 mm → 0.25Δ
tca = 10 * 1.0 / 40
assert LET[nearest(tca, [0.10, 0.20, 0.25, 0.40])] == 'C' and near(tca, 0.25, 1e-9)
show('實戰 106 師特 29', f'TCA={tca:.3f}Δ', 'C 0.25Δ')
# 110 師高 46（physopt-s115b-u6b-110-46）官方 B：+6, nu 30 → 0.20 D
lca = 6 / 30
assert LET[nearest(lca, [0.10, 0.20, 1.00, 2.00])] == 'B' and near(lca, 0.20, 1e-9)
show('實戰 110 師高 46', f'LCA={lca:.3f} D', 'B 0.20 D')
# 108 生普 16（physopt-s115b-u6b-108-216）官方 B：+12, nu 30 → 0.40 D
lca = 12 / 30
assert LET[nearest(lca, [0.05, 0.40, 2.50, 18.99])] == 'B' and near(lca, 0.40, 1e-9)
show('實戰 108 生普 16', f'LCA={lca:.3f} D', 'B 0.40 D')

# ---------- 題庫 id 存在、官方答案一致 ----------
bank = {}
for f in glob.glob(os.path.join(ROOT, 'content', 'bank', 'physopt', '**', '*.json'), recursive=True):
    d = json.load(io.open(f, encoding='utf-8'))
    sid = d['set']['id']
    for q in d.get('questions', []):
        bank[f"{sid}-{q['n']}"] = q

expect = {
    # 例題
    'physopt-s115b-u6b-112-210': 'A', 'physopt-s115b-u6b-113-6': 'D', 'physopt-s115c-teacher-u11-2': 'A',
    'physopt-s115b-u6b-109-310': 'D', 'physopt-s115c-teacher-u11-6': 'D', 'physopt-s115c-teacher-u11-5': 'D',
    'physopt-s115c-optq-109-222': 'C',
    # 第二輪新增例題（觀念題）
    # 111 師高 47：非光學中心才模糊、PC 低 ν → TCA（u11 l2 第 8 步「臨床線索」）
    'physopt-s115b-u6b-111-47': 'A',
    # 106 師特 40：綠清楚 → 焦點在後 → 加凸（u11 l3 第 5 步 RAM–GAP）
    'physopt-s115c-u11-106-140': 'A',
    # 106 師特 45：正鏡枕狀（u11 l6 第 2、3 步；l4 第 1 步、l5 第 1、4 步）
    'physopt-s115c-u11-106-145': 'C',
    # 107 師特 11：RK 使中央變平 → 球面像差增加（u11 l4 第 5 步）
    'physopt-s115c-u11-107-111': 'D',
    # 112 師高 46：總像差用波前感測儀（u11 l7 第 4 步）；原 practice 移為例題
    'physopt-s115c-u11-112-46': 'A',
    # 實戰
    'physopt-s115b-u6b-106-129': 'C', 'physopt-s115b-u6b-110-46': 'B', 'physopt-s115b-u6b-108-216': 'B',
    'physopt-s115c-teacher-u11-3': 'D', 'physopt-s115c-u11-106-49': 'A',
    # 107 生普 23：最常見高階像差＝彗差（u11 l5 第 2 步）
    'physopt-s115c-optq-107-223': 'B',
}
for qid, a in expect.items():
    assert qid in bank, qid
    q = bank[qid]
    assert q.get('answer') == a, (qid, q.get('answer'), a)
    assert '疑義' not in json.dumps(q, ensure_ascii=False), qid
    print(f'題庫 {qid}: 官方 {q.get("answer")} ／ 採用 {a}')

# 片段中 practice 的 qids 與 expect 一致
src = json.load(io.open(os.path.join(ROOT, 'tools', 'final-exam-qa', 'src', '31-u11.json'), encoding='utf-8'))
for L in src:
    for s in L['steps']:
        for qid in s.get('qids', []):
            assert qid in expect, qid

# 例題：每題題幹與選項照題庫原文（去空白比對），共 12 題（6 考點 × 2）
import re
ex_map = {
    '112 生普 10': 'physopt-s115b-u6b-112-210', '113 師高 6': 'physopt-s115b-u6b-113-6',
    '107 師高 45': 'physopt-s115c-teacher-u11-2', '111 師高 47': 'physopt-s115b-u6b-111-47',
    '109 生特 10': 'physopt-s115b-u6b-109-310', '106 師特 40': 'physopt-s115c-u11-106-140',
    '108 師高 13': 'physopt-s115c-teacher-u11-6', '106 師特 45': 'physopt-s115c-u11-106-145',
    '112 師高 48': 'physopt-s115c-teacher-u11-5', '107 師特 11': 'physopt-s115c-u11-107-111',
    '109 生普 22': 'physopt-s115c-optq-109-222', '112 師高 46': 'physopt-s115c-u11-112-46',
}
norm = lambda s: re.sub(r'\s+', '', s)
exs = [s for L in src for s in L['steps'] if s['type'] == 'example']
assert len(exs) == 12, len(exs)
for s in exs:
    key = [k for k in ex_map if k in s['title']]
    assert len(key) == 1, s['title']
    q = bank[ex_map[key[0]]]
    body = q['stem'].split('\n\n', 1)[-1]
    assert norm(body) in norm(s['problem']), key
    for i, c in enumerate(q['choices']):
        assert norm(f'({LET[i]}) {c}') in norm(s['problem']), (key, c)
    assert f'({q["answer"]})' in s['answer'] or f'（{q["answer"]}）' in s['answer'], (key, s['answer'])
    print(f'例題 {key[0]}: 題幹選項與題庫一致，答案 {q["answer"]}')


# ---------- 審查修正（第 10、11、13 筆） ----------
# 10：帶號 P_F − P_C = P/ν；負透鏡為負，大小 |P|/ν
assert near(-10 / 50, -0.20, 1e-12) and near(abs(-10) / 50, 0.20, 1e-12)
show('審查10 負透鏡帶號色差', -10 / 50, 'P_F − P_C = −0.20 D，LCA 大小 0.20 D')
# 11：只給曲率（±0.20 m）與 ν = 50 時仍需 nd：nd 1.50 → 0.10 D、nd 1.60 → 0.12 D
_lca = lambda nd: (nd - 1) * (1 / 0.20 - 1 / -0.20) / 50
assert near(_lca(1.50), 0.10, 1e-12) and near(_lca(1.60), 0.12, 1e-12)
show('審查11 只給曲率時 nd 有用', (_lca(1.50), round(_lca(1.60), 4)), '已給 P 與 ν 時折射率才用不到')
# 13：偏移量 ÷ 微透鏡焦距 ≈ 斜率：0.10 mm ÷ 10 mm = 0.01
assert near(0.10e-3 / 10e-3, 0.01, 1e-12)
show('審查13 Hartmann–Shack', 0.10e-3 / 10e-3, '斜率約 0.01（無單位）')

print('ALL OK')
