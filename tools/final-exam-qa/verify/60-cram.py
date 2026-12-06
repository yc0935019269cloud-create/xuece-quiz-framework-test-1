# -*- coding: utf-8 -*-
"""驗算 src/60-cram.json（l8 必背總表）。純標準函式庫。

1. 每一題 check 都是從前面片段原樣複製：q／choices／answer／explain／kind 完全相同（不出新題，答案已在原片段驗算）。
2. 總表裡的關鍵數字與公式字串，同時出現在總表的那張卡、以及對應那一課的片段裡（一字不差）。
3. 結構：intro、10 張必背卡＋「🚫 不用花時間（總表）」6 行、recap；沒有 example、practice。
"""
import io, json, os, sys

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src')


def load(n):
    with io.open(os.path.join(SRC, n + '.json'), encoding='utf-8') as f:
        return json.load(f)


def text_of(obj):
    return json.dumps(obj, ensure_ascii=False)


cram = load('60-cram')
assert isinstance(cram, list) and len(cram) == 1
L = cram[0]
assert L['id'] == 'l8' and L['title'] == '必背總表：考前 10 分鐘掃一遍' and L.get('pace') == 'free'
steps = L['steps']
types = [s['type'] for s in steps]
assert types[0] == 'intro' and types[-1] == 'recap'
assert 'example' not in types and 'practice' not in types, '這一課不放 example／practice'
raw = text_of(cram)
assert '???' not in raw and '�' not in raw

# ---------- 1. 檢核題來源 ----------
SOURCES = [  # (片段, 步驟序號 0 起算, 考點)
    ('10-info', 11, 'G5'),
    ('21-u6', 4, 'K6-1'),
    ('22-u7u8', 5, 'K7-1'),
    ('23-u9', 12, 'K9-3'),
    ('31-u11', 18, 'K11-3'),
    ('41-u12', 22, 'K12-5'),
    ('41-u12', 34, 'K12-8'),
    ('51-geo', 15, 'R3'),
]
checks = [s for s in steps if s['type'] == 'check']
assert 5 <= len(checks) <= 8, len(checks)
assert len(checks) == len(SOURCES)
for c, (frag, idx, kp) in zip(checks, SOURCES):
    src = load(frag)[0]['steps'][idx]
    assert src['type'] == 'check', (frag, idx)
    for k in ('kind', 'q', 'choices', 'answer', 'explain', 'hint'):
        assert c.get(k) == src.get(k), '%s 第 %d 步的 %s 不同' % (frag, idx, k)
    assert c == src, '%s 第 %d 步：整題要原樣複製' % (frag, idx)
    print('check %-6s ← %s 步驟 %d：answer=%r  OK' % (kp, frag, idx, c['answer']))

# ---------- 2. 關鍵字串：總表卡 ↔ 原課片段 ----------
cards = {s['title']: s for s in steps if s['type'] == 'card'}
KEYS = {
    '① 考試規則與單位鐵則': ('10-info', [
        '8:10–9:10', '25 題選擇', '75 分', '非選 25 分', '2/3', '1/3', '「至少一半」（9/9）', '「七成」（9/30）',
        '稜鏡效應 Z = P × h 的 h', '橫向色像差 TCA = P × h ÷ ν 的 h', '頂點距離 d、眼軸長、曲率半徑',
        '非常非常多題']),
    '② 單元六：強度、反射相位、干涉': ('21-u6', [
        'I ∝ A²', 'I₂ / I₁ = (A₂ / A₁)²', 'I = I₁ + I₂ + 2√(I₁I₂)·cosΔφ', 'Δφ = 2π·ΔL/λ',
        '反轉 180°（π）', 'Imax = (√I₁ + √I₂)²', 'Imin = (√I₁ − √I₂)²', 'd ＝ λ/(4n膜)', '(m + ½)λ',
        '總相位差', '起初同相', '(2m+1)π', '反射最弱', 'n膜² ＝ n空氣 × n鏡片']),
    '③ 單元七：完整眼模型數字（考試會考）': ('22-u7u8', [
        '+7.70 mm', '+48.83 D', '+6.80 mm', '−5.88 D', '| 水晶體皮質前 | 3.60 mm | +10.00 mm | +5.00 D |',
        '| 水晶體核前 | 4.15 mm | +7.91 mm | +2.53 D |', '| 水晶體核後 | 6.57 mm | −5.76 mm | +3.47 D |',
        '| 水晶體皮質後 | 7.20 mm | −6.00 mm | +8.33 D |', '1.35／1.60 mm', '−15.71', '−17.05／+22.78 mm', 'n′/f₂', '+43.05 D', '+19.11 D', '+58.64 D',
        '1.376', '1.336', '1.386／1.406', '24.00 mm', '24.385 mm', '+1 D 遠視',
        '+60 D／1.333／5.55 mm', '+22.22 mm']),
    '④ 單元八：眼軸 2.7 D 與頂點距離': ('22-u7u8', [
        '−2.70 D', 'Fs = 1/(1/Fc + d) = Fc/(1 + d·Fc)', 'Fc = Fs/(1 − d·Fs)', '12 mm ＝ 0.012 m',
        '| −4.00 | −4.20 |', '| −10.00 | −11.36 |', '| +4.00 | +3.82 |', '| +10.00 | +8.93 |',
        '以常用 12 mm 估算，±4 D 內差不到 0.25 D（其他頂點距離照公式算）', '| −8.00 | −8.85 |', '−5.4 D', '0.37 mm', '1/3 mm']),
    '⑤ 單元九：調節三句話': ('23-u9', [
        'Ao = UF − U', 'Ao ≈ As(1 + 2dPs)', '遠視 Ao ＞ As；近視 Ao ＜ As', 'U = −3 D',
        '3.00 D', '2.00 D', '4.00 D', '先減掉 d', '全矯正隱形為 0', '近似式的結論', '−dAs']),
    '⑥ 單元十一：色像差連環計算': ('31-u11', [
        'ν = (nd − 1)/(nF − nC)', 'P = (n − 1)(1/r₁ − 1/r₂)', 'LCA = P/ν（D）', 'TCA = Ph/ν（Δ，h 用公分）',
        '587.6 nm', '486.1 nm', '656.3 nm', 'Z = Ph', '12 mm = 1.2 cm、1.2 mm = 0.12 cm',
        '帶號 P_F − P_C = P/ν', '|P|/ν', '題目已給鏡片屈光力 P 與阿貝數 ν 時，另給的折射率', '只給曲率半徑時仍要用 nd 先算 P']),
    '⑦ 單元十一：Seidel、雷射眩光、Zernike、紅綠': ('31-u11', [
        '斜向像散、場曲、畸變', '球面像差、彗差', '正鏡枕狀、負鏡桶狀', '兩條互相垂直的焦線',
        '球面像差增加', '彗差、三葉草、球面像差', '斜率成正比', '偏移量 ÷ 微透鏡焦距 ≈ 斜率', 'RAM', 'GAP', '色弱者也可以做紅綠測試']),
    '⑧ 單元十二（上）：16 個名詞中英對照': ('41-u12', [
        'diffraction', 'Airy disk', 'Rayleigh criterion', 'minimum angle of resolution', 'Snellen acuity',
        'decimal acuity', 'logarithm of the MAR', 'spatial frequency', 'contrast', 'point spread function',
        'modulation transfer function', 'cutoff frequency', 'contrast threshold',
        'contrast sensitivity function', 'lateral inhibition', 'Pelli-Robson chart',
        '點擴散函式', '調制轉換函式', '截止頻率', '對比閾值', '對比敏感度函式', '神經側抑制', '萬國',
        '第一暗環以內的中央亮盤', '艾里繞射圖案']),
    '⑨ 單元十二（下）：數字與 CSF 三型': ('41-u12', [
        '30 cpd', '60 cpd', '1° ＝ 60′', '0.02', '2.5～3.0 mm', 'θ ＝ 1.22 λ/D', 'cpd ＝ 30 × 小數視力',
        '第一暗環', '截止頻率', 'MTF(fc) ＝ 0，在它以上不再傳遞對比', '連續全對的最後一行', '屈光不正未矯正、弱視', '白內障、角膜水腫等介質混濁', '青光眼、視神經炎、多發性硬化',
        '神經側抑制', 'Pelli-Robson']),
    '⑩ 幾何光學：薄透鏡、稜鏡、厚透鏡': ('51-geo', [
        'V = U + P', 'f₂ = 1/P', 'm = U/V', 'Z = 100 × 偏移 ÷ 距離', 'δ ≈ (n − 1)A', '薄稜鏡近似', 'Z = P × h', '依期中範圍選的複習',
        'd̄ = d/n', 'Pe = P₁ + P₂ − d̄P₁P₂', 'Pv = Pe/(1 − d̄P₁)', 'Pf = Pe/(1 − d̄P₂)',
        '1 倍焦距分實虛、2 倍焦距分大小', '| 2f 外 | 實像、倒立 |', '縮小', '等大', '虛像、正立']),
}
LESSON_OF = {'10-info': 'l1', '21-u6': 'l2', '22-u7u8': 'l3', '23-u9': 'l4', '31-u11': 'l5', '41-u12': 'l6', '51-geo': 'l7'}
assert len(KEYS) == 10
n_keys = 0
for title, (frag, keys) in KEYS.items():
    assert title in cards, '找不到總表卡：' + title
    body = '\n'.join(cards[title]['body'])
    src_text = text_of(load(frag)).replace('\\n', '\n')
    lid = LESSON_OF[frag]
    assert ('📍 忘了看：%s〈' % lid) in body, title + ' 最後一行要指回 ' + lid
    assert body.rstrip().splitlines()[-1].startswith('📍 忘了看：'), title + ' 最後一行要是「忘了看」'
    for k in keys:
        assert k in body, '%s：總表卡裡沒有「%s」' % (title, k)
        assert k in src_text, '%s：%s 片段裡找不到同樣的字串「%s」' % (title, frag, k)
        n_keys += 1
    print('card %-26s ↔ %s：%d 個關鍵字串一致' % (title, frag, len(keys)))

# 審查第 1 輪已更正的舊寫法不可再出現在總表（只看總表自己寫的卡、intro、recap；檢核題是原樣複製）
own = text_of([s for s in steps if s['type'] != 'check'])
for bad in ('70～75%', 'MTF ＝ 0 ＝', '偏移＝斜率', 'δ = (n', '全部換公尺', '一律換成公尺', '±4 D 以內差不到 0.25 D。'):
    assert bad not in own, '總表仍有舊寫法：' + bad
# 第 9 步（⑤）口訣要標近似式；第 8 步（④）門檻要標 12 mm；R4 要標複習
c5 = '\n'.join(cards['⑤ 單元九：調節三句話']['body'])
assert '近似式的結論' in c5
assert '以常用 12 mm 估算' in '\n'.join(cards['④ 單元八：眼軸 2.7 D 與頂點距離']['body'])
assert '依期中範圍選的複習' in '\n'.join(cards['⑩ 幾何光學：薄透鏡、稜鏡、厚透鏡']['body'])
print('舊寫法檢查 OK')

# 16 個名詞的表要剛好 16 列
t16 = [x for x in cards['⑧ 單元十二（上）：16 個名詞中英對照']['body'] if x.startswith('| ') and not x.startswith('| 中文')]
assert len(t16) == 16, len(t16)

# ---------- 3. 不用花時間（總表）6 行＝10-info 總覽原文 ----------
nope = cards['🚫 不用花時間（總表）']
lines = [b for b in nope['body'] if b.startswith('- ')]
info = [s for s in load('10-info')[0]['steps'] if s.get('title') == '🚫 不用花時間（總覽）'][0]
assert lines == [b for b in info['body'] if b.startswith('- ')] and len(lines) == 6
for tag in ('單元六', '單元八', '單元九', '單元十一', '單元十二', '幾何光學'):
    assert sum(l.startswith('- ' + tag + '：') for l in lines) == 1, tag
assert steps[-2]['title'] == '🚫 不用花時間（總表）'
print('不用花時間（總表）6 行與 10-info 總覽一致')

print('關鍵字串共 %d 個，全部在總表與原課片段一致' % n_keys)
print('ALL OK')
