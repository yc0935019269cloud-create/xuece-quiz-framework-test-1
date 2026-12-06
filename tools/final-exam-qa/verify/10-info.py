# -*- coding: utf-8 -*-
"""驗算 src/10-info.json（課 l1 考前必讀）。純標準函式庫。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lesson1_common import check_q, check_answers, text_scan, practice_ids

NAME = '10-info'
ok = lambda a, b, tol=0.005: abs(a - b) <= tol

# 例題：107 師高 45（physopt-s115c-teacher-u11-2）橫向色像差，h 用公分
P, nu, h_mm = 7.00, 30, 12
h_cm = h_mm / 10
Z = P * h_cm
tca = Z / nu
print('107 師高 45：Z =', round(Z, 3), 'Δ, TCA =', round(tca, 4), 'Δ → 採用 (A) 0.28Δ')
assert ok(Z, 8.4) and ok(tca, 0.28)
# 陷阱數字：用 mm 或 m 代入都選不到
assert ok(P * h_mm / nu, 2.8) and ok(P * (h_mm / 1000) / nu, 0.0028, 1e-6)
for wrong in (5.14, 12.83, 17.5):
    assert not ok(tca, wrong, 0.01)
check_q('physopt-s115c-teacher-u11-2', 'A')

# 檢核題（觀念題，依據：E:\主控台\報告\生理光學考試資訊.md 四-1、五；考點清單 G1–G5）
# 1 考試時間 8:10–9:10 → B；2 25 題選擇 75 分＋非選 25 分 → D；3 2/3＋1/3 → A；4 h 用公分 → C
assert 25 * 3 == 75 and 75 + 25 == 100
check_answers(NAME, ['B', 'D', 'A', 'C'])
print('check 答案：B D A C（觀念題，依據考試資訊報告）')

assert practice_ids(NAME) == []
# 審查 23：不把 70～75% 寫成老師原話；「全部是老師親口講的」改成如實敘述
import json as _json
from _lesson1_common import frag, check_orig
_t = _json.dumps(frag(NAME), ensure_ascii=False)
assert '70～75%' not in _t and '全部是老師課堂上親口講的' not in _t
assert '「至少一半」（9/9）' in _t and '「七成」（9/30）' in _t and '75 分' in _t
# 審查 20：例題和題庫原題逐字相同
check_orig(NAME, '107 師高 45', 'physopt-s115c-teacher-u11-2')
text_scan(NAME)
print('ALL OK')
