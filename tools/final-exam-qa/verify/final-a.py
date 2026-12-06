# -*- coding: utf-8 -*-
"""final-a.html（期末快速複習 3D 頁：單元六～九）例題與頁面數字獨立驗算。
執行：python tools/final-exam-qa/verify/final-a.py ；全部通過最後印 ALL OK。
只用標準函式庫。單位：屈光力、聚散度用 D、距離換成公尺再算（老師的單位鐵則）。
"""
import math
import sys
sys.stdout.reconfigure(encoding='utf-8')


def say(tag, val, ans):
    print(f'{tag}: 算出 {val}，採用答案 {ans}')


def r2(x):
    return round(x + 1e-12, 2)


# ---------- s1：題庫 physopt-u6-q 第 12 題（自編模擬題；id physopt-u6-q-12，答案 D：4I₀） ----------
# 依據：physopt-u6-wave.json l2「波強度 I ∝ A²」「疊加」「建設性與破壞性干涉」卡。
def inten(A1, A2, dL):            # I = I₁ + I₂ + 2√(I₁I₂)cos(2πΔL/λ)，ΔL 以波長為單位；I ∝ A²
    I1, I2 = A1 * A1, A2 * A2
    return I1 + I2 + 2 * math.sqrt(I1 * I2) * math.cos(2 * math.pi * dL)

assert inten(2, 0, 0) / inten(1, 0, 0) == 4                 # 振幅加倍 → 強度 4 倍
I_con = inten(1, 1, 0)                                      # 兩道都是 I₀ = 1、同相
assert abs(I_con - 4) < 1e-12 and abs(I_con - (math.sqrt(1) + math.sqrt(1)) ** 2) < 1e-12
assert abs(inten(1, 1, 0.5)) < 1e-12                        # 反相：全暗
say('s1 u6-q-12 完全建設性', I_con, '4I₀ → (D)')
# 例題 2：題庫 physopt-u6-q 第 11 題（自編模擬題；id physopt-u6-q-11，答案 A：1/4）
ratio = inten(0.5, 0, 0) / inten(1, 0, 0)                  # 振幅一半
assert abs(ratio - 0.25) < 1e-12
say('s1 u6-q-11 振幅一半', ratio, '1/4 → (A)')
# 頁面「看動畫」#2：第 1 步 A₁ = 0.5 → I = 0.25（是振幅 1 的 0.25 倍）
assert f'{0.5 * 0.5:.2f}' == '0.25'

# ---------- s2：113 師高 48（老師課堂題；id physopt-teacher-u6-3，官方答案 C：1/4 波長） ----------
# 依據：physopt-u6-wave.json l4「反射相位反轉」「抗反射膜：四分之一波長」卡：低 n → 高 n 反射翻 π。
def flip(n1, n2):
    return math.pi if n2 > n1 else 0.0

n_air, n_film, n_cr39 = 1.0, 1.38, 1.498       # 膜的 n 介於空氣與鏡片之間（MgF₂ 1.38，CR-39 約 1.50）
extra = flip(n_air, n_film) - flip(n_film, n_cr39)          # 兩次都翻 → 差 0
assert extra == 0
for k, want in ((1/2, 'bright'), (1/3, 'partial'), (1/4, 'dark'), (1/5, 'partial')):
    dphi = 2 * math.pi * (2 * k) + extra       # 膜厚 k 個「膜內波長」，來回 2k 個波長
    c = math.cos(dphi)
    kind = 'bright' if abs(c - 1) < 1e-9 else 'dark' if abs(c + 1) < 1e-9 else 'partial'
    assert kind == want, (k, kind)
# 也用頁面的反射係數符號檢查：r = (n₁ − n₂)/(n₁ + n₂) < 0 ⇔ 翻轉
assert (n_air - n_film) / (n_air + n_film) < 0 and (n_film - n_air) / (n_film + n_air) > 0
say('s2 113師高48 抗反射膜', '1/4 波長 → 來回差 1/2 波長 → 相消', '1/4 波長 → (C)')
# 例題 2：題庫 physopt-u6-q 第 25 題（自編模擬題；id physopt-u6-q-25，答案 A）。觀念題，依據 physopt-u6-wave.json l4「反射相位反轉」卡。
opts = {'A': flip(1.0, 1.5), 'B': flip(1.5, 1.0), 'C': flip(1.333, 1.0)}   # D 透射：不翻
assert [k for k, v in opts.items() if v] == ['A']
# 頁面「看動畫」#2：第 1 步 n₁ = 1.00、n₂ = 1.50 → 反射率 R = ((1.5 − 1)/(1.5 + 1))² = 4.00%
assert f'{((1.5 - 1) / (1.5 + 1)) ** 2 * 100:.2f}' == '4.00'
say('s2 u6-q-25 哪個反射翻', '只有空氣→玻璃（低→高）', '(A)')

# ---------- s3：109 師特 12（老師課堂題；id physopt-s115b-teacher-u7-4，官方答案 B） ----------
# 依據：physopt-u7-eye.json l2「六個面各有多強」、l3「精密模型眼總表」卡。觀念題：角膜後表面 r = 6.8 mm（7.7 是前表面）。
surf = [  # (位置 mm, 曲率半徑 mm, 前方 n, 後方 n)
    (0.00, 7.70, 1.000, 1.376),
    (0.50, 6.80, 1.376, 1.336),
    (3.60, 10.00, 1.336, 1.386),
    (4.15, 7.91, 1.386, 1.406),
    (6.57, -5.76, 1.406, 1.386),
    (7.20, -6.00, 1.386, 1.336),
]
Ps = [(n2 - n1) / (r / 1000) for (_, r, n1, n2) in surf]
assert [r2(p) for p in Ps] == [48.83, -5.88, 5.00, 2.53, 3.47, 8.33], [r2(p) for p in Ps]
Pc = Ps[0] + Ps[1] - (0.0005 / 1.376) * Ps[0] * Ps[1]
assert r2(Pc) == 43.05, Pc


def trace(surfs):
    """平行光（y = 1 mm、角度 0）近軸追跡；回傳等效屈光力與最後一面後的焦點位置（mm，從角膜量）。"""
    y, nu = 1.0, 0.0             # nu = n·u（約化角）
    for i, (x, r, n1, n2) in enumerate(surfs):
        P = (n2 - n1) / (r / 1000)
        nu = nu - y / 1000 * P   # n′u′ = nu − yP（y 換成公尺）
        if i + 1 < len(surfs):
            t = surfs[i + 1][0] - x
            y = y + (nu / n2) * t
    nlast = surfs[-1][3]
    Pe = -nu / (1.0 / 1000)      # 入射高 1 mm：Pe = −(n′u′)/y₀
    back = y / (-(nu / nlast))   # 最後一面到焦點
    return Pe, surfs[-1][0] + back

Pe, F2 = trace(surf)
lens = surf[2:]
Pl, _ = trace([(x - 3.6, r, 1.336 if i == 0 else n1, n2) for i, (x, r, n1, n2) in enumerate(lens)])
Pl = Pl * 1.0                    # 水晶體在房水中：起始 n = 1.336，但等效屈光力定義不變
assert abs(Pe - 58.64) < 0.02, Pe
assert abs(F2 - 24.385) < 0.01, F2
assert abs(Pl - 19.11) < 0.02, Pl
U_eye = 1.336 / ((24.00 - 1.60) / 1000) - Pe                 # U = n′/(H₂→視網膜) − Pe：約 +1 D 遠視（眼軸 24.00 mm，H₂ 在 1.60 mm）
assert 0.5 < U_eye < 1.5, U_eye
P_red = (1.333 - 1) / 0.00555
assert r2(P_red) == 60.0 and r2(1.333 / 60 * 1000) == 22.22
say('s3 精密模型眼 全眼／水晶體／F₂', (round(Pe, 2), round(Pl, 2), round(F2, 3)), '+58.64 D／+19.11 D／24.385 mm（教材數字）')
say('s3 109師特12', '角膜後表面 r 應為 6.8 mm', '(B) 錯 → 選 B')
# 例題 2：111 師高 34（老師課堂題；id physopt-s115b-teacher-u7-5，官方答案 D：③＞②＞①＝④）。依據 physopt-u7-eye.json l1 折射率。
nidx = {'①房水': 1.336, '②角膜': 1.376, '③水晶體': 1.406, '④玻璃體': 1.336}
order = sorted(nidx, key=lambda k: -nidx[k])
assert order[0] == '③水晶體' and order[1] == '②角膜' and nidx['①房水'] == nidx['④玻璃體']
assert 1.386 > 1.376                                   # 水晶體皮質也比角膜大
say('s3 111師高34 折射率排序', order, '③＞②＞①＝④ → (D)')

# ---------- s4：109 師高 38（id physopt-s115b-u8-109-38，官方答案 C：約增加近視 2.60 D） ----------
n_, P0 = 1.333, 60.0
L1 = 22.22 + 1.00
U1 = n_ / (L1 / 1000) - P0
assert r2(U1) == -2.59, U1
assert abs(abs(U1) - 2.60) < 0.02 and abs(abs(U1) - 2.60) < min(abs(abs(U1) - x) for x in (1.00, 5.00))
say('s4 109師高38 眼軸 23.22 mm', r2(U1), '約增加近視 2.60 D → (C)')
# 頁面估算 −2.7 × ΔL
assert r2(-2.7 * (L1 - 22.22)) == -2.70
# 例題 2：106 師高 36（id physopt-s115b-u8-106-36，官方答案 B：約 1.0 mm）
L_em = n_ / P0 * 1000
L_my = n_ / (P0 - 2.5) * 1000                 # 軸性：P 不變，L = n′/(P + U)
dLmm = L_my - L_em
assert r2(L_em) == 22.22 and r2(L_my) == 23.18 and abs(dLmm - 0.966) < 0.002, (L_em, L_my, dLmm)
assert min((0.5, 1.0, 1.5, 2.0), key=lambda x: abs(x - dLmm)) == 1.0
assert min((0.5, 1.0, 1.5, 2.0), key=lambda x: abs(x - 2.5 / 2.7)) == 1.0
say('s4 106師高36 近視 −2.50 眼軸差', round(dLmm, 3), '約 1.0 mm → (B)')
# 頁面「看動畫」#2：L = 23.18 mm → 比正視長 0.96 mm、U = −2.49 D、估算 −2.59 D
assert r2(23.18 - 22.22) == 0.96 and r2(n_ / 0.02318 - P0) == -2.49 and r2(-2.7 * (23.18 - 22.22)) == -2.59
# 頁面預設 L = 24.00 mm
assert r2(n_ / 0.024 - P0) == -4.46

# ---------- s5：110 師高 15（id physopt-s115b-u8-110-15，官方答案 C：−7.06 DS） ----------
Uc = n_ / 0.02424 - 61.5                     # 角膜平面＝隱形眼鏡度數
assert r2(Uc) == -6.51, Uc
d = 0.012
Fs = Uc / (1 + d * Uc)                       # 隱形 → 框架：Fs = Fc/(1 + d·Fc)
Fs_b = 1 / (1 / Uc + d)                      # 第八單元更正後寫法 Fs = 1/(1/Uc + d)
assert abs(Fs - Fs_b) < 1e-12 and r2(Fs) == -7.06, Fs
Fs_page = -6.51 / (1 + d * -6.51)            # 頁面拉桿 Fc = −6.51
assert r2(Fs_page) == -7.06, Fs_page
assert abs(Fs / (1 - d * Fs) - Uc) < 1e-12   # 反過來 Fc = Fs/(1 − d·Fs)
say('s5 110師高15', r2(Fs), '−7.06 DS → (C)（−6.50 是隱形眼鏡度數）')
# 教材表（d = 12 mm）與「±4 D 以內差不到 0.25 D」
for Fc, want in ((-4, -4.20), (-8, -8.85), (-10, -11.36), (4, 3.82), (10, 8.93)):
    assert r2(Fc / (1 + d * Fc)) == want, (Fc, Fc / (1 + d * Fc))
for k in range(-400, 401):
    Fc = k / 100
    if Fc:
        assert abs(Fc / (1 + d * Fc) - Fc) < 0.25, Fc
assert abs(-5 / (1 - 0.06) - -5) > 0.25 and abs(5 / 1.06 - 5) > 0.25
# 例題 2：106 師高 16（id physopt-exam-u4-106-vh-16，官方答案 B：+3.82 DS）
Fs2 = 4.00 / (1 + d * 4.00)
assert r2(Fs2) == 3.82 and r2(Fs2 - 4) == -0.18, Fs2
assert r2(4.00 / (1 - d * 4.00)) == 4.20          # 方向用反 → 選項 (C) 陷阱
say('s5 106師高16 +4.00 隱形 → 框架', r2(Fs2), '+3.82 DS → (B)')

# ---------- s6：老師講義例題 6（老師課堂題；id physopt-s115b-teacher-u9-12，答案 C：5.41 D） ----------
def spec(Ps, dv_mm, ds_cm):
    dv = dv_mm / 1000
    As = 100 / ds_cm
    UF = Ps / (1 - dv * Ps)
    Vs = Ps - As
    U = Vs / (1 - dv * Vs)
    return As, UF, U, UF - U, As * (1 + 2 * dv * Ps)

As, UF, U, A0, approx = spec(12, 14, 25)
assert r2(As) == 4.00 and r2(UF) == 14.42 and r2(U) == 9.01 and r2(A0) == 5.41 and r2(approx) == 5.34, (As, UF, U, A0, approx)
say('s6 講義例題6 +12 D', r2(A0), '5.41 D → (C)；近似式 5.34 D')
As, UF, U, A0m, approxm = spec(-12, 14, 25)
assert r2(UF) == -10.27 and r2(U) == -13.07 and r2(A0m) == 2.80 and r2(approxm) == 2.66
say('s6 對照 講義例題5 −12 D', r2(A0m), '2.80 D（近似 2.66 D）')
assert A0 > As > A0m                          # 遠視框架吃力、近視框架省力
# 例題 2：108 師高 14（id physopt-s115b-u9-108-14，官方答案 B：需較少調節力）。觀念題，依據 physopt-u9-accommodation.json l3。
# 教材表數字感：看角膜前 33.3 cm，+8.00 D 遠視：隱形 3.00 D；框架 12 mm（框架度數 +7.30，物到鏡片 32.1 cm）約 3.59 D
Fs8 = 8 / (1 + 0.012 * 8)
assert r2(Fs8) == 7.30
_, UF8, U8, A08, _ = spec(Fs8, 12, 33.3 - 1.2)
A0_cl = 8 - (8 - 1 / 0.333)                   # 隱形：U_F = +8、U = −1/0.333 → A₀ = 3.00
assert r2(A0_cl) == 3.00 and r2(A08) == 3.59 and A08 > A0_cl, (A08, A0_cl)
say('s6 108師高14 遠視框架 vs 隱形', (r2(A08), r2(A0_cl)), '隱形較少 → (B)')
# 第 1 步（裸眼）頁面預設：U_F = −1 D、物在眼前 25 cm → A₀ = −1 − (−4) = 3 D
assert r2(-1 - (-100 / 25)) == 3.00

# ================= 審查第 1 輪修正（codex-round1：04、05、06、07、20、22、26） =================
# 04：口訣「遠視 A₀ ＞ As」是近似式 As(1+2dPs) 的結論；精確式一階展開 As(1+2dPs−dAs)。頁面結果列改用實際 A₀、As 比。
As_, _, _, A0s, aps = spec(0.25, 12, 25)
assert r2(As_) == 4.00 and abs(A0s - 3.8393) < 1e-4 and A0s < As_ and aps > As_, (A0s, aps)
say('04 +0.25 D、12 mm、鏡前 25 cm', round(A0s, 4), 'A₀ ＜ As（近似式會說 ＞，結果列改用實際值）')
lin = As_ * (1 + 2 * 0.012 * 0.25 - 0.012 * As_)            # 一階展開
assert abs(lin - A0s) < 0.02, lin
for Ps_ in (12, 4, -4, -12):                                 # 度數夠大時口訣與實際一致
    a = spec(Ps_, 14, 25)
    assert (a[3] > a[0]) == (Ps_ > 0), Ps_
# 05：「±4 D 以內差不到 0.25 D」只在 12 mm 估算成立；16 mm 時 −4 D 已差 0.2735 D
d16 = -4 / (1 - 0.016 * 4)
assert abs(abs(d16 - -4) - 0.2735) < 1e-4 and abs(d16 - -4) > 0.25
say('05 −4.00 D、16 mm', round(d16, 4), '差 0.27 D → 改寫成「以 12 mm 估算」')
# 06：Δφ 是總相位差。路程差 1.5λ：起初同相 → 3π 全暗；起初差 π → 4π 最亮
def I_tot(dL, phi0=0.0):
    return 2 + 2 * math.cos(2 * math.pi * dL + phi0)
assert abs(I_tot(1.5)) < 1e-12 and abs(I_tot(1.5, math.pi) - 4) < 1e-12
say('06 ΔL = 1.5λ', (round(I_tot(1.5), 6), round(I_tot(1.5, math.pi), 6)), '起初同相全暗、起初差 π 最亮 → 通則標「總相位差、起初同相」')
# 07：¼ 波膜只保證反相；空氣／1.38／1.50 垂直入射仍有 ≈1.41% 反射；理想完全消光 n膜² ＝ n入射 × n基材
Rq = ((1.38 ** 2 - 1 * 1.50) / (1.38 ** 2 + 1 * 1.50)) ** 2
assert abs(Rq * 100 - 1.41) < 0.01, Rq
assert abs(((math.sqrt(1.5) ** 2 - 1.5) / (math.sqrt(1.5) ** 2 + 1.5)) ** 2) < 1e-15
say('07 空氣／1.38／1.50 ¼ 波膜', f'{Rq * 100:.2f}%', '「反射最弱」；完全消光要 n膜 = √1.50 ≈ 1.225')
# 22：完整六面表與基點（physopt-u7-eye.json l2「六個面各有多強」、l3「精密模型眼總表」）
assert [r2(p) for p in Ps] == [48.83, -5.88, 5.00, 2.53, 3.47, 8.33]
f1 = -1 / Pe * 1000; f2 = 1.336 / Pe * 1000
assert r2(f1) == -17.05 and r2(f2) == 22.78, (f1, f2)
# 反向追跡（光由右往左）求 F₁ 位置：把眼睛左右翻轉、追平行光
rev = [(7.20 - x, -r, n2, n1) for (x, r, n1, n2) in reversed(surf)]
_, Fb = trace(rev)
F1 = 7.20 - Fb
assert abs(F1 - -15.71) < 0.01, F1
H1 = F1 - f1; H2 = F2 - f2
assert abs(H1 - 1.35) < 0.01 and abs(H2 - 1.60) < 0.01, (H1, H2)
assert abs((H1 + (1.336 - 1) / Pe * 1000) - 7.08) < 0.01 and abs((H2 + (1.336 - 1) / Pe * 1000) - 7.33) < 0.01
say('22 F₁／f₁／f₂／H₁／H₂', (round(F1, 2), round(f1, 2), round(f2, 2), round(H1, 2), round(H2, 2)), '−15.71／−17.05／+22.78／+1.35／+1.60（教材原表）')
# 26：位置結果列分「視網膜上／視網膜後多少 mm」（容差 = 拉桿精度 0.01 mm 的一半）
def where(x, ax):
    return 'on' if abs(x - ax) <= 0.005 else ('behind %.2f' % (x - ax) if x > ax else 'inside')
assert where(24.00, 24) == 'on' and where(24.39, 24) == 'behind 0.39' and where(22.22, 22.22) == 'on' and where(22.50, 22.22) == 'behind 0.28'
say('26 x = 24.39 mm（精密）', where(24.39, 24), '視網膜後 0.39 mm（≈ F₂）')

# 20：例題題幹與選項和題庫原題逐字相同（去掉題庫的【出處】開頭）
import io, os, re, json, html as _h
WT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
page = io.open(os.path.join(WT, 'lab', 'physopt', 'final-a.html'), encoding='utf-8').read()
def bankq(rel, n):
    for q in json.load(io.open(os.path.join(WT, 'content', 'bank', 'physopt', rel), encoding='utf-8'))['questions']:
        if q['n'] == n:
            return q
def ex_p(title):
    m = re.search(r'<h3>例題 \d｜' + re.escape(title) + r'<span class="src">.*?</span></h3>\s*<p>(.*?)</p>', page, re.S)
    return _h.unescape(re.sub(r'<[^>]+>', '', m.group(1)))
for title, rel, n in (('抗反射膜厚度', 'teacher/physopt-teacher-u6.json', 3),
                      ('哪個數字錯？', 's115b/physopt-s115b-teacher-u7.json', 4),
                      ('折射率排序', 's115b/physopt-s115b-teacher-u7.json', 5),
                      ('長 1 mm 多幾度', 's115b/physopt-s115b-u8-109.json', 38),
                      ('反著問：近視 2.50 D 差幾 mm', 's115b/physopt-s115b-u8-106.json', 36),
                      ('眼軸 → 隱形 → 框架', 's115b/physopt-s115b-u8-110.json', 15),
                      ('遠視隱形 +4.00 換框架', 'exam/physopt-exam-u4-106-vh.json', 16),
                      ('遠視戴框架看近', 's115b/physopt-s115b-teacher-u9.json', 12),
                      ('遠視換隱形眼鏡：調節變多還變少？', 's115b/physopt-s115b-u9-108.json', 14)):
    q = bankq(rel, n)
    stem = q['stem'].split('\n\n', 1)[1] if q['stem'].startswith('【') else q['stem']
    want = stem + ' ' + '　'.join('(%s) %s' % ('ABCD'[i], c) for i, c in enumerate(q['choices']))
    norm = lambda t: re.sub(r'[ 　\n]+', ' ', t).strip()     # 只統一空白（半形／全形），文字逐字比
    got = ex_p(title)
    assert norm(got) == norm(want), (title, got, want)
say('20 例題原題逐字', '9 題題幹＋選項與題庫相同', 'OK')

print('ALL OK')
