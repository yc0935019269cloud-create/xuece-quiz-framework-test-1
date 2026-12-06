# -*- coding: utf-8 -*-
"""41-u12.json（l6 單元十・十二：瞳孔與影像品質）驗算。純標準函式庫。
觀念題依據：content/learn/physopt/physopt-u12-quality.json（l3 瑞利判準／最佳瞳孔、l4 c/deg、
l5 MAR／logMAR、l6 PSF、l7 MTF／截止頻率、l8 CSF／三型／Pelli-Robson）、physopt-u10-pupil.json（最佳瞳孔 2.5～3 mm）。
"""
import glob
import io
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ARCMIN_PER_RAD = 180 / math.pi * 60  # 由 π = 180°、1° = 60′ 推，≈ 3438


def show(tag, val, ans):
    print(f"{tag}: 算出 {val} ／ 採用 {ans}")


# --- 例題：107 師特 37（teacher-u12-2）θ = 1.22 λ/D
th = 1.22 * 550e-9 / 3e-3 * ARCMIN_PER_RAD
assert round(th, 2) == 0.77
assert round(550e-9 / 3e-3 * ARCMIN_PER_RAD, 2) == 0.63  # 陷阱選項 (A)
assert round(ARCMIN_PER_RAD) == 3438
show("107師特37", round(th, 3), "(B) 0.77′")

# --- 例題：112 師高 33  6/30
dec = 6 / 30
mar = 1 / dec
lm = math.log10(mar)
assert abs(dec - 0.2) < 1e-12 and abs(mar - 5) < 1e-9 and round(lm, 1) == 0.7
show("112師高33", (dec, mar, round(lm, 3)), "(B) 0.2、5.0、0.7")

# --- 檢核：0.5 全對、0.4 對 3、0.3 對 2
v = 0.5 - (3 + 2) * 0.02
assert abs(v - 0.40) < 1e-9
show("檢核 logMAR", round(v, 2), "0.40")

# --- 例題：108 師高視光 11（teacher-u12-5）
v = 0.9 - (3 + 1) * 0.02
assert abs(v - 0.82) < 1e-9
assert abs((0.9 - 3 * 0.02) - 0.84) < 1e-9 and abs((0.9 - 6 * 0.02) - 0.78) < 1e-9
show("108師高視光11", round(v, 2), "(B) 0.82")

# --- 每字 0.02
assert abs(0.1 / 5 - 0.02) < 1e-12

# --- 視力 ↔ cpd：cpd = 60′ ÷ (2 × MAR) = 30 × 小數
def cpd_from_decimal(d):
    return 60 / (2 * (1 / d))

assert abs(cpd_from_decimal(1.0) - 30) < 1e-9
assert abs(cpd_from_decimal(2.0) - 60) < 1e-9
show("檢核 2.0→cpd", cpd_from_decimal(2.0), "60")

# --- 例題：113 師高視光 3（teacher-u12-6）30 cpd → MAR 1′ → 20/20
mar30 = (60 / 30) / 2
assert abs(mar30 - 1) < 1e-12
assert abs(cpd_from_decimal(20 / 15) - 40) < 1e-9
assert abs(cpd_from_decimal(20 / 40) - 15) < 1e-9
assert abs(cpd_from_decimal(20 / 60) - 10) < 1e-9
show("113師高視光3", f"MAR {mar30}′", "(B) 20/20")

# --- 例題：107 師特視光 3  ①20/30 ②0.8 ③logMAR0.2 ④15cpd
vals = {"①": 20 / 30, "②": 0.8, "③": 1 / (10 ** 0.2), "④": 15 / 30}
order = sorted(vals, key=vals.get)
assert order == ["④", "③", "①", "②"]
show("107師特視光3", {k: round(x, 3) for k, x in vals.items()}, "(D) ④<③<①<②")

# --- 例題：110 生普 5 (D) 1.5 mm
th15 = 1.22 * 550e-9 / 1.5e-3
assert abs(th15 - 4.47e-4) < 0.01e-4
assert round(th15 * ARCMIN_PER_RAD, 2) == 1.54
show("110生普5 (D)", round(th15 * ARCMIN_PER_RAD, 3), "(C) 為錯誤敘述")

# --- practice：111 師高 2（optq-111-2）表格計分
rows = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0]
correct = [5, 5, 5, 5, 4, 5, 4, 3, 0, 0, 0]
v = (rows[0] + 0.1) - 0.02 * sum(correct)
assert abs(v - 0.38) < 1e-9
show("111師高2 (practice)", round(v, 2), "(A) 0.38")

# --- practice：108 生普 8  0.5 → log2
assert round(math.log10(2), 1) == 0.3

# --- 觀念題依據（不需計算）
# Airy disk＝艾里斑、Rayleigh criterion 亮心落第一暗環：u12 l3、l9 名詞卡
# 萬國視力＝小數視力：u12 l5（老師強調 1202 1 00:25:22）
# MTF＝影像對比÷物體對比、截止頻率＝MTF=0：u12 l7；PSF：u12 l6；CSF 倒 U、側抑制、Pelli-Robson 字同大：u12 l8
# 三型：u12 l8 表；第四型不用背：報告四-2
# 最佳瞳孔 2.5～3.0 mm：u10 physopt-u10-pupil.json、u12 l3


# ===== 第二輪新增例題 =====
# --- 例題：106 師高花東補考 26（teacher-u12-1）θ = 1.22 λ/D 的變化方向
def theta(lam, D):
    return 1.22 * lam / D
assert theta(450e-9, 3e-3) < theta(550e-9, 3e-3)      # (A) 波長變短 → 變小，(A) 錯
assert theta(550e-9, 2e-3) > theta(550e-9, 3e-3)      # (B) 瞳孔變小 → 變大，(B) 對
assert 17e-3 * theta(550e-9, 3e-3) < 22e-3 * theta(550e-9, 3e-3)  # (C) 焦距小 → 視網膜上變小
show("106師高花東26", "D 小 → θ 大", "(B)")

# --- 例題：108 師高視光 1（s114 exam108 vh-op-1）
mar_66 = 6 / 6
mar_20200 = 200 / 20
assert abs(1 / mar_66 - 1) < 1e-12 and mar_66 != 5        # (C) 錯
assert abs(math.log10(mar_20200) - 1.0) < 1e-12           # (D) 對
show("108師高視光1", f"20/200 MAR {mar_20200}′ logMAR {math.log10(mar_20200)}", "(D)")

# --- 例題：111 師高視光 2 兩種算法（optq-111-2，表格同 practice 段）
v2 = 0.7 - 0.02 * (4 + 5 + 4 + 3)
assert abs(v2 - 0.38) < 1e-9
assert sum([5, 5, 5, 5, 4, 5, 4, 3]) == 36 and abs(1.1 - 36 * 0.02 - 0.38) < 1e-9
show("111師高視光2 (example)", round(v2, 2), "(A) 0.38")

# --- 自編題：MTF 算影像對比
img = 0.5 * 0.8
assert abs(img - 0.4) < 1e-12 and 0 * 0.8 == 0
assert abs(0.8 / 0.5 - 1.6) < 1e-12  # (B) 陷阱
show("自編 MTF", (img, 0), "(A) 0.4；0")

# --- K12-5 卡片 flow：1.0 → MAR 1′ → 週期 2′ → 60/2 = 30
assert 60 / (2 * 1) == 30 and 60 / (2 * 0.5) == 60 and 60 / (2 * 2) == 15

# --- 觀念題依據（第二輪）
# 自編 看英文選中文（C）：lateral inhibition＝神經側抑制（u12 l8）；TCA＝橫向色像差（u11）
# 自編 看中文選縮寫（D）：MAR／CSF／PSF／cpd（u12 l4、l6、l8、本片段名詞卡）
# 111 師高視光 1（D）：Pelli-Robson 1 m、測低頻、白內障與視路疾病都能測（u12 l8 Pelli–Robson 卡）
# 108 師高視光 5（C）：第一型＝屈光不正（u12 l8 三型表）
# 108 師高 1（D）：針孔太小 → 繞射（u12 l3 針孔卡）

# --- 題庫 id 與答案核對
idx = {}
for f in glob.glob(os.path.join(ROOT, "content", "bank", "**", "*.json"), recursive=True):
    try:
        d = json.load(io.open(f, encoding="utf-8"))
    except Exception:
        continue
    if not isinstance(d, dict) or "questions" not in d:
        continue
    for q in d["questions"]:
        idx[f"{d['set']['id']}-{q['n']}"] = q

expect = {
    # 例題
    "physopt-s115c-teacher-u12-1": "B",
    "physopt-s115c-teacher-u12-2": "B",
    "physopt-s115c-u12-112-33": "B",
    "physopt-s115c-teacher-u12-5": "B",
    "physopt-s115c-teacher-u12-6": "B",
    "s114-optometry-exam107-u01-vt-op-3": "D",
    "physopt-s115c-optq-112-6": "C",
    "physopt-s115c-teacher-u12-9": "C",
    "physopt-s115b-u10-110-205": "C",
    # 第二輪新增例題
    "physopt-s115c-teacher-u12-3": "D",
    "physopt-s115c-teacher-u12-8": "C",
    "physopt-s115c-optq-111-1": "D",
    "s114-optometry-exam108-u01-vh-op-1": "D",
    # practice
    "physopt-s115c-optq-111-2": "A",
    "physopt-s115c-optq-110-50": "B",
    "physopt-s115c-u12-108-208": "B",
    "physopt-s115c-optq-107-104": "B",
    "physopt-s115c-optq-110-1": "C",
    "physopt-s115c-optq-109-102": "B",
}
for qid, ans in expect.items():
    assert qid in idx, qid
    q = idx[qid]
    assert q["answer"] == ans, (qid, q["answer"])
    e = q.get("explain") or ""
    e = " ".join(e) if isinstance(e, list) else e
    assert "疑義" not in e, qid
    show(qid, q["answer"], ans)

# --- 片段本身：practice qids 都在 expect、單選答案索引合法
frag = json.load(io.open(os.path.join(ROOT, "tools", "final-exam-qa", "src", "41-u12.json"), encoding="utf-8"))
for les in frag:
    for s in les["steps"]:
        if s["type"] == "practice":
            for qid in s["qids"]:
                assert qid in expect and qid in idx, qid
        if s["type"] == "check" and s["kind"] == "single":
            assert 0 <= s["answer"] < len(s["choices"])
    ex_n = sum(1 for s in les["steps"] if s["type"] == "example")
    assert ex_n == 18, ex_n  # 9 個考點 × 2 題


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

_fidelity('41-u12.json', {
    12: 'physopt-s115b-u10-107-137', 13: 'physopt-s115c-teacher-u12-1', 16: 's114-optometry-exam112-u01-vh-vo-33',
    17: 's114-optometry-exam108-u01-vh-op-1', 20: 'physopt-s115c-teacher-u12-5', 21: 'physopt-s115c-optq-111-2',
    24: 'physopt-s115c-teacher-u12-6', 25: 's114-optometry-exam107-u01-vt-op-3', 32: 'physopt-s115c-optq-112-6',
    33: 'physopt-s115c-optq-111-1', 36: 'physopt-s115c-teacher-u12-9', 37: 'physopt-s115c-teacher-u12-8',
    40: 'physopt-s115b-u10-110-205', 41: 'physopt-s115c-teacher-u12-3'})

# ---------- 審查修正（第 1、2 筆） ----------
# 01：108 師高視光 11 漏算跨行（0.7 行）的 1 個字 → 0.9 − 3×0.02 = 0.84 → (C)；只算 2 個字才是 0.86
assert abs((0.9 - 3 * 0.02) - 0.84) < 1e-9 and abs((0.9 - 2 * 0.02) - 0.86) < 1e-9
show('審查01 漏算跨行 1 字', round(0.9 - 3 * 0.02, 2), '(C) 0.84（陷阱）；正解 (B) 0.82')
# 02：起點＝從最大字起連續全對的最後一行。111 師高視光 2：連續全對到 0.7（0.6 只對 4）
rows = [(1.0, 5), (0.9, 5), (0.8, 5), (0.7, 5), (0.6, 4), (0.5, 5), (0.4, 4), (0.3, 3), (0.2, 0), (0.1, 0), (0.0, 0)]
k = 0
while rows[k][1] == 5:
    k += 1
start = rows[k - 1][0]
after = sum(c for _, c in rows[k:])
v = start - 0.02 * after
assert abs(start - 0.7) < 1e-9 and after == 16 and abs(v - 0.38) < 1e-9
assert abs((1.1 - 0.02 * sum(c for _, c in rows)) - 0.38) < 1e-9          # 另一種算法
assert abs((0.5 - 0.02 * (4 + 3)) - 0.36) < 1e-9                         # 誤從 0.5 起算 → 0.36（選項沒有）
show('審查02 111 師高視光2', round(v, 2), '(A) 0.38')
# 108 師高視光 11 同一通則：連續全對到 0.9，之後 3＋1 個
assert abs((0.9 - 0.02 * 4) - 0.82) < 1e-9

print("ALL OK")
