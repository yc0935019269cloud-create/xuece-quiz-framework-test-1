# -*- coding: utf-8 -*-
"""final-b.html（期末快速複習 3D 頁：單元十一 眼球像差）例題獨立驗算。
執行：python tools/final-exam-qa/verify/final-b.py ；全部通過最後印 ALL OK。
只用標準函式庫。單位：屈光力用 D；稜鏡效應的離軸距離 h 用公分（老師的單位鐵則）。
"""
import sys
sys.stdout.reconfigure(encoding='utf-8')


def say(tag, val, ans):
    print(f'{tag}: 算出 {val}，採用答案 {ans}')


# ---------- s1：112 生普 10（題庫 id physopt-s115b-u6b-112-210，官方答案 A：58.11 及 0.17 D） ----------
nC, nF, nd, P = 1.521, 1.530, 1.523, 10.00
nu = (nd - 1) / (nF - nC)                      # 阿貝數
K = P / (nd - 1)                               # 形狀因子：P = (n − 1)K（教材 physopt-u11-aberration.json l2 第 3 步卡片推導）
PF, PC = (nF - 1) * K, (nC - 1) * K            # 藍光、紅光各自的屈光力
lca = PF - PC
assert round(nu, 2) == 58.11, nu
assert abs(lca - P / nu) < 1e-12               # P_F − P_C 恰好等於 P/ν
assert round(lca, 2) == 0.17, lca
say('s1 112生普10 阿貝數', round(nu, 4), '58.11')
say('s1 112生普10 P_F／P_C', (round(PF, 3), round(PC, 3)), '10.13 D／9.96 D（頁面詳解用的中間值）')
assert round(PF, 2) == 10.13 and round(PC, 2) == 9.96
say('s1 112生普10 LCA', round(lca, 4), '0.17 D → (A)')

# ---------- s2：113 師高 6（題庫 id physopt-s115b-u6b-113-6，官方答案 D：0.02 稜鏡度） ----------
nd2, nF2, nC2, P2, hmm = 1.5, 1.50460, 1.49598, 10.00, 1.2
nu2 = (nd2 - 1) / (nF2 - nC2)
assert round(nu2) == 58, nu2
hcm = hmm / 10                                  # 1.2 mm = 0.12 cm
Z = P2 * hcm                                    # Prentice：Z = P × h（h 用公分）
tca = Z / nu2
assert abs(Z - 1.2) < 1e-12, Z
assert round(tca, 2) == 0.02, tca
say('s2 113師高6 阿貝數', round(nu2, 4), '≈ 58')
say('s2 113師高6 稜鏡效應 Z', round(Z, 4), '1.2 Δ')
say('s2 113師高6 TCA', round(tca, 4), '0.02 Δ → (D)')
# 頁面動畫用 ν = 58（滑桿整數）時也要顯示 0.02
assert round(P2 * hcm / 58, 2) == 0.02
# 陷阱：h 誤用 mm → 12 Δ → 12/58 ≈ 0.21 → 會選到 (C) 0.2，所以一定要換公分
trap = P2 * hmm / nu2
assert round(trap, 1) == 0.2
say('s2 陷阱（h 用 mm）', round(trap, 4), '0.2（錯誤選項 C）')

# ---------- s3：109 生特 10（題庫 id physopt-s115b-u6b-109-310，官方答案 D） 觀念題 ----------
# 依據：physopt-u11-aberration.json l3 第 5、6 步卡片——綠光焦點在前、紅光在後；綠清楚 → 焦點在後 → 加正（GAP）；
#       比的是清晰度，色弱者也能做（選項 B 正確）；白內障水晶體變黃 → 紅色較清楚（選項 C 正確）。
# 頁面「看動畫」設 e = −0.5（紅綠中間參考焦點在視網膜後 0.5 D），綠、紅焦點各 ±0.25 D：
e = -0.5
g, r = e + 0.25, e - 0.25                       # 綠光、紅光離視網膜（＋＝在前）
assert abs(g) < abs(r)                          # 綠光較貼近 → 綠色較清楚 → 要加正，題目 (D)「加負」錯
say('s3 109生特10 綠／紅離視網膜', (g, r), '綠較清楚 → 加正；(D) 說加負 → 錯，選 (D)')

# ---------- s4：108 師高 13（老師課堂題，題庫 id physopt-s115c-teacher-u11-6，官方答案 D：③④⑤） 觀念題 ----------
# 依據：physopt-u11-aberration.json l6 第 5 步卡片、l1 第 4 步卡片——眼鏡在意斜向像散（徑向散光）、場曲、畸變。
glasses = {'徑向散光', '場曲', '畸變'}
opts = {'A': {'球面像差', '彗星像差', '徑向散光'}, 'B': {'彗星像差', '徑向散光', '場曲'}, 'C': {'球面像差', '彗星像差', '畸變'}, 'D': {'徑向散光', '場曲', '畸變'}}
ans4 = [k for k, v in opts.items() if v == glasses]
assert ans4 == ['D']
say('s4 108師高13', ans4, '(D) ③④⑤')

# ---------- s5：112 師高 48（老師課堂題，題庫 id physopt-s115c-teacher-u11-5，官方答案 D） 觀念題 ----------
# 依據：physopt-u11-aberration.json l4 第 5 步卡片——近視雷射把中央角膜磨平、周邊相對陡 → 球面像差「增加」；
#       (D)「近視雷射手術後，球面像差會減少」錯。A、B、C 依 l4 第 4 步卡片（正球面像差、大瞳孔 0.5～1.0 D、剪刀反射）為正確敘述。
say('s5 112師高48', 'D', '(D) 雷射後球面像差會增加，不是減少')

# ===================== 第二輪：每格第 2 題 =====================
# ---------- s1 例題 2：109 師高 49（老師課堂題，題庫 id physopt-s115c-teacher-u11-1，官方答案 A：0.15 D） ----------
P1b, nu1b, n1b = 5.50, 36, 1.6
lca1b = P1b / nu1b
assert round(lca1b, 2) == 0.15, lca1b
trap1b = P1b * n1b / nu1b                       # 多乘折射率 → 0.24（選項 B）
assert round(trap1b, 2) == 0.24, trap1b
say('s1 109師高49 LCA', round(lca1b, 4), '0.15 D → (A)；陷阱多乘 n＝0.24（B）')

# ---------- s2 例題 2：107 師高 45（老師課堂題，題庫 id physopt-s115c-teacher-u11-2，官方答案 A：0.28Δ） ----------
P2b, nu2b, hmm2b = -7.00, 30, 12
hcm2b = hmm2b / 10                              # 12 mm = 1.2 cm
Z2b = abs(P2b) * hcm2b
tca2b = Z2b / nu2b
assert abs(Z2b - 8.4) < 1e-12, Z2b
assert round(tca2b, 2) == 0.28, tca2b
say('s2 107師高45 Z', round(Z2b, 4), '8.4 Δ')
say('s2 107師高45 TCA', round(tca2b, 4), '0.28 Δ → (A)；看動畫設 P=−7、h=12 mm、ν=30')

# ---------- s3 例題 2：110 師高 10（老師課堂題，題庫 id physopt-s115c-teacher-u11-3，官方答案 D） 觀念題 ----------
# 依據：physopt-u11-aberration.json l3（紅綠測試）——紅清楚 → 焦點在視網膜前 → 加負（RAM）；(D)「正透鏡」錯。
e3b = 0.5                                        # 看動畫設紅綠中間參考焦點在視網膜前 0.5 D
g3b, r3b = e3b + 0.25, e3b - 0.25
assert abs(r3b) < abs(g3b)                       # 紅光較貼近 → 紅色清楚 → 加負
say('s3 110師高10 綠／紅離視網膜', (g3b, r3b), '紅較清楚 → 加負；(D) 說正透鏡 → 錯，選 (D)')

# ---------- s4 例題 2：106 師特 45（國考題，題庫 id physopt-s115c-u11-106-145，官方答案 C） 觀念題 ----------
# 依據：physopt-u11-aberration.json l5、l6——球面邊緣折太多；彗差外圈離像點越遠；正鏡片枕狀、負鏡片桶狀；斜向像散兩條焦線。
truth4b = {'A': False, 'B': False, 'C': True, 'D': False}
assert [k for k, v in truth4b.items() if v] == ['C']
say('s4 106師特45', 'C', '(C) 正鏡片枕狀畸變')

# ---------- s5 例題 2：109 生普 22（國考題，題庫 id physopt-s115c-optq-109-222，官方答案 C） 觀念題 ----------
# 依據：physopt-u11-aberration.json l7 第 2 步——2 階（離焦、散光）＝低階；彗差、三葉草、球面像差＝高階。
order5b = {'A': 4, 'B': 3, 'C': 2, 'D': 3}      # 球面像差 Z4、彗差 Z3、屈光異常（離焦／散光）Z2、三葉草 Z3
assert [k for k, v in order5b.items() if v == 2] == ['C']
say('s5 109生普22', 'C', '(C) 屈光異常＝低階')

# ===================== 審查第 1 輪修正（codex-round1 第 10、12、13、19、20 筆） =====================
# 第 10 筆：帶號 P_F − P_C = P/ν 與大小 |P|/ν 分開。負鏡片 P = −10 D、ν = 50 → 帶號 −0.20 D、LCA 大小 0.20 D
Kn = -10.0 / (nd - 1)
dn = (nd - 1) / 50                                # 讓 ν = 50 的 nF − nC
signed = dn * Kn
assert abs(signed - (-10.0 / 50)) < 1e-12 and round(signed, 2) == -0.20 and round(abs(signed), 2) == 0.20
say('第10筆 負鏡片 −10 D、ν=50', (round(signed, 4), round(abs(signed), 4)), '帶號 −0.20 D；LCA 取大小 0.20 D')

# 第 12 筆：綠較清楚只代表紅綠中間參考焦點偏後。反例：中點在視網膜後 0.10 D、紅綠各距中點 0.25 D
mid = -0.10
g12, r12 = mid + 0.25, mid - 0.25                 # ＋＝在視網膜前
assert g12 > 0 and r12 < 0 and abs(g12) < abs(r12)  # 綠焦點仍在視網膜前，但綠較清楚 → 中點偏後 → 加正
say('第12筆 中點後 0.10 D', (round(g12, 2), round(r12, 2)), '綠在前 0.15、紅在後 0.35，綠仍較清楚 → 中間參考焦點偏後，加正')

# 第 13 筆：Hartmann–Shack 偏移量 ∝ 斜率；偏移量 ÷ 微透鏡焦距 ≈ 斜率（f = 10 mm、偏 0.10 mm → 0.01）
slope = 0.10 / 10
assert abs(slope - 0.01) < 1e-12
say('第13筆 波前斜率', slope, '偏移 0.10 mm ÷ 焦距 10 mm ≈ 0.01')

# 第 19 筆：P = 0、h = 12 mm → Z = 0（原因是度數 0，不是從光心穿過）
assert 0.0 * (12 / 10) == 0
say('第19筆 P=0、h=12 mm', 0.0, 'Z = 0：度數 0 不偏折（頁面分 P=0／h=0 顯示原因）')

# 第 20 筆：例題題幹與選項逐字對照題庫原題（去掉 HTML 標籤與題庫【出處】開頭）
import json, glob, html, os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
bank = {}
for f in glob.glob(os.path.join(ROOT, 'content', 'bank', 'physopt', '**', '*.json'), recursive=True):
    d = json.load(open(f, encoding='utf-8'))
    sid = d.get('set', {}).get('id')
    for q in d.get('questions', []):
        bank[q.get('id') or f"{sid}-{q.get('n')}"] = q
page = open(os.path.join(ROOT, 'lab', 'physopt', 'final-b.html'), encoding='utf-8').read()
exs = re.findall(r'<div class="ex">\s*<h3>.*?</h3>\s*<p>(.*?)</p>', page, re.S)
plain = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()
want_ids = ['physopt-s115b-u6b-112-210', 'physopt-s115c-teacher-u11-1',
            'physopt-s115b-u6b-113-6', 'physopt-s115c-teacher-u11-2',
            'physopt-s115b-u6b-109-310', 'physopt-s115c-teacher-u11-3',
            'physopt-s115c-teacher-u11-6', 'physopt-s115c-u11-106-145',
            'physopt-s115c-teacher-u11-5', 'physopt-s115c-optq-109-222']
assert len(exs) == len(want_ids), len(exs)
for qid, ex in zip(want_ids, exs):
    q = bank[qid]
    stem = re.sub(r'^【[^】]*】\s*', '', q['stem']).strip()
    orig = stem + ' ' + ' '.join(f'({"ABCD"[i]}) {c}' for i, c in enumerate(q['choices']))
    nows = lambda t: re.sub(r'\s+', '', t)          # 只忽略空白（選項標號前後的排版空格）
    assert nows(plain(ex)) == nows(orig), (qid, plain(ex), orig)
    say('第20筆 原題逐字', qid, f'一致；官方答案 {q["answer"]}')

print('ALL OK')
