# -*- coding: utf-8 -*-
"""期末考點總整理：覆蓋檢核（考點清單每一條 ↔ 文字課／必背總表／例題／3D 格）。

用法：python tools/final-exam-qa/coverage.py
- 讀「組好的」content/learn/physopt/physopt-final-review.json（先跑 assemble.py）與 lab/physopt/final-a～d.html。
- 考點編號、一句話、等級、出處直接從 docs/期末考點總整理/考點清單.md 的表格讀出（不手抄）。
- 下面 MAP 是「考點 → 在哪裡、要命中哪些關鍵字」的對照；腳本實際到檔案裡找：
  文字課卡片要命中關鍵字、例題要真的存在（≥2 題；G 類與 K9-4 例外）、必背總表卡要命中關鍵字、
  3D 格（section）要命中關鍵字。任何一條不成立 → 該列 ❌、最後 exit 1。
- 輸出 docs/期末考點總整理/覆蓋檢核表.md（✅／❌ 都由腳本判定，不手填）。
"""
import io, json, os, re, sys, html

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PACK = os.path.join(ROOT, 'content', 'learn', 'physopt', 'physopt-final-review.json')
LIST = os.path.join(ROOT, 'docs', '期末考點總整理', '考點清單.md')
OUT = os.path.join(ROOT, 'docs', '期末考點總整理', '覆蓋檢核表.md')
PAGES = ['final-a', 'final-b', 'final-c', 'final-d']

# ---------------------------------------------------------------- 讀資料
pack = json.load(io.open(PACK, encoding='utf-8'))
LES = {l['id']: l for l in pack['lessons']}
CRAM = LES['l8']

# 考點清單表格：| 編號 | 考點 | 等級 | 出處 |
KP = {}
for line in io.open(LIST, encoding='utf-8'):
    m = re.match(r'^\|\s*((?:G|K|R|X)[0-9A-Z\-]*)\s*\|(.*)\|\s*$', line.strip())
    if not m:
        continue
    cells = [c.strip() for c in m.group(2).split('|')]
    if len(cells) < 3:
        continue
    KP[m.group(1)] = {'desc': cells[0], 'level': cells[1], 'src': cells[2]}


def strip_tags(s):
    s = re.sub(r'<script.*?</script>', ' ', s, flags=re.S)
    s = re.sub(r'<(sub|sup)>(.*?)</\1>', r'\2', s, flags=re.S)
    s = re.sub(r'<[^>]+>', '', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


SEC = {}       # (page, sid) -> dict
EXTRA = {}     # (page, 'gloss'/'skip') -> text
for p in PAGES:
    raw = io.open(os.path.join(ROOT, 'lab', 'physopt', p + '.html'), encoding='utf-8').read()
    main = raw.split('<main>', 1)[1].split('</main>', 1)[0]
    for m in re.finditer(r'<section class="idea" id="(s\d+)"[^>]*>(.*?)</section>', main, flags=re.S):
        sid, body = m.group(1), m.group(2)
        h2 = re.search(r'<h2>(.*?)</h2>', body, flags=re.S).group(1)
        h2 = strip_tags(re.sub(r'<span class="no">.*?</span>', '', h2))
        ol = re.search(r'<ol class="steps">(.*?)</ol>', body, flags=re.S)
        lis = [strip_tags(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', ol.group(1), flags=re.S)] if ol else []
        exs = re.findall(r'<div class="ex">(.*?)</div>', body, flags=re.S)
        ex_titles = [strip_tags(re.search(r'<h3>(.*?)</h3>', e, flags=re.S).group(1)) for e in exs]
        SEC[(p, sid)] = {'title': h2, 'steps': lis, 'ex': ex_titles, 'text': strip_tags(body)}
    g = re.search(r'<div class="gloss" id="gloss">(.*?)</table>', main, flags=re.S)
    if g:
        EXTRA[(p, 'gloss')] = strip_tags(g.group(1))
    sk = re.search(r'<p class="skip">(.*?)</p>', main, flags=re.S)
    EXTRA[(p, 'skip')] = strip_tags(sk.group(1)) if sk else ''

# ---------------------------------------------------------------- 對照表
# cards：[(卡片標題片段, [關鍵字…])]；ex：例題標題（或題幹）裡的出處片段；cram：總表卡標題片段＋關鍵字；
# d3：[(頁, 格 id 或 'gloss', [關鍵字…])]；None＝無 3D（要寫理由）
MAP = {
 'G1': dict(les='l1', cards=[('G1 考試時間', ['8:10–9:10'])], ex=[], cram=('①', ['8:10–9:10']), d3=None),
 'G2': dict(les='l1', cards=[('G2 題型配分', ['25 題選擇', '75 分'])], ex=[], cram=('①', ['25 題選擇 75 分'])),
 'G3': dict(les='l1', cards=[('G3 範圍', ['2/3', '1/3'])], ex=[], cram=('①', ['約 2/3', '約 1/3'])),
 'G4': dict(les='l1', cards=[('G4 出題來源', ['「至少一半」（9/9）', '「七成」（9/30）'])], ex=[],
            cram=('①', ['「至少一半」（9/9）', '「七成」（9/30）'])),
 'G5': dict(les='l1', cards=[('G5 單位鐵則', ['公分', '公尺'])], ex=['107 師高 45'], cram=('①', ['用公分（cm）', '用公尺（m）']),
            d3=[('final-b', 's2', ['公分']), ('final-d', 's3', ['公分'])]),
 'G6': dict(les='l1', cards=[('G6 單元十二的名詞', ['非常非常多題'])], ex=[], cram=('①', ['非常非常多題']),
            d3=[('final-c', 'gloss', ['國考有時寫中文'])]),
 'K6-1': dict(les='l2', cards=[('K6-1', ['I ∝ A²'])], ex=['振幅一半，強度剩多少', '反著問：強度剩 1/9'], cram=('②', ['I ∝ A²']),
              d3=[('final-a', 's1', ['I ∝ A²'])]),
 'K6-2': dict(les='l2', cards=[('K6-2', ['180°'])], ex=['113 年第二次師 48', '109 生特 31'], cram=('②', ['反轉 180°（π）', '反射最弱']),
              d3=[('final-a', 's2', ['180°', '反射最弱'])]),
 'K6-3': dict(les='l2', cards=[('K6-3', ['cosΔφ'])], ex=['相位差 π/2 時多亮', '從路程差判斷亮暗'], cram=('②', ['cosΔφ', '總相位差']),
              d3=[('final-a', 's1', ['同相'])]),
 'K7-1': dict(les='l3', cards=[('K7-1（上）', ['+58.64 D', '1.376']), ('K7-1（下）', ['24.00 mm', '22.22 mm'])],
              ex=['109 師特 12', '111 師高 34'], cram=('③', ['+58.64 D', '22.22 mm', '4.15 mm', '−15.71', '−17.05／+22.78 mm']), d3=[('final-a', 's3', ['58.64'])]),
 'K8-1': dict(les='l3', cards=[('K8-1', ['2.7'])], ex=['112 師高 38', '114 師高 33'], cram=('④', ['−2.70 D']),
              d3=[('final-a', 's4', ['2.7'])]),
 'K8-2': dict(les='l3', cards=[('K8-2', ['Fc/(1 + d·Fc)', '0.25 D'])], ex=['110 師高 15', '106 師高 16'],
              cram=('④', ['Fc/(1 + d·Fc)', '以常用 12 mm 估算']), d3=[('final-a', 's5', ['頂點距離', '12 mm 估算'])]),
 'K9-1': dict(les='l4', cards=[('K9-1', ['Ao = UF − U'])], ex=['108 師特 45', '111 師高 37'], cram=('⑤', ['Ao = UF − U']),
              d3=[('final-a', 's6', ['UF − U'])]),
 'K9-2': dict(les='l4', cards=[('K9-2', ['As(1 + 2dPs)'])], ex=['107 師高 38', '107 師高 7'], cram=('⑤', ['As(1 + 2dPs)']),
              d3=[('final-a', 's6', ['(1 + 2dPs)'])]),
 'K9-3': dict(les='l4', cards=[('K9-3', ['Ao ＞ As', 'Ao ＜ As'])], ex=['108 師高 14', '109 師特 44'],
              cram=('⑤', ['遠視 Ao ＞ As；近視 Ao ＜ As', '近似式的結論']), d3=[('final-a', 's6', ['遠視', '近似式'])]),
 'K9-4': dict(les='l4', cards=[('K9-4', ['單位', '變數', '老師的準備建議'])], ex=['106 師高 45'], cram=('⑤', ['| 式子 | 用在哪 |']),
              d3=None),
 'K10-1': dict(les='l6', cards=[('K10-1＝K12-9', ['2.5～3.0 mm'])], ex=['110 生普 5', '108 師高 1（針孔'],
               cram=('⑨', ['2.5～3.0 mm']), d3=[('final-c', 's4', ['2.5～3.0'])]),
 'K11-1': dict(les='l5', cards=[('色像差（一）', ['阿貝數']), ('色像差（二）', ['LCA = P / ν', 'h 用公分'])],
               ex=['112 生普 10', '113 師高 6'], cram=('⑥', ['ν = (nd − 1)/(nF − nC)', 'TCA = Ph/ν', '|P|/ν']),
               d3=[('final-b', 's1', ['阿貝數', 'LCA']), ('final-b', 's2', ['TCA', '公分'])]),
 'K11-2': dict(les='l5', cards=[('色弱者也可以做紅綠測試', ['色弱', '清晰度'])], ex=['109 生特 10', '106 師特 40'],
               cram=('⑦', ['色弱者也可以做紅綠測試']), d3=[('final-b', 's3', ['色弱'])]),
 'K11-3': dict(les='l5', cards=[('Seidel（賽德爾）像差（一）', ['成因']), ('配鏡三種、眼睛兩種', ['斜向像散、場曲、畸變', '球面像差、彗差'])],
               ex=['108 師高 13', '106 師特 45'], cram=('⑦', ['斜向像散、場曲、畸變', '球面像差、彗差']),
               d3=[('final-b', 's4', ['畸變', '彗差'])]),
 'K11-4': dict(les='l5', cards=[('近視雷射後夜間眩光', ['中央角膜磨平', '球面像差'])], ex=['112 師高 48', '107 師特 11'],
               cram=('⑦', ['中央角膜磨平', '球面像差增加']), d3=[('final-b', 's5', ['磨平', '球面像差'])]),
 'K11-5': dict(les='l5', cards=[('Zernike', ['3 階以上']), ('波前感測器', ['斜率'])], ex=['109 生普 22', '112 師高 46'],
               cram=('⑦', ['2 階低階', '3 階以上高階', '波前感測器', '斜率成正比']), d3=[('final-b', 's5', ['Zernike', '成正比'])]),
 'K11-6': dict(les='l5', cards=[('稜鏡效應會跟色像差一起考', ['Z = P·h'])], ex=['107 師高 45', '111 師高 47'],
               cram=('⑥', ['Z = Ph']), d3=[('final-b', 's2', ['稜鏡'])]),
 'K12-1': dict(les='l6', cards=[('K12-1 名詞（一）', ['diffraction', 'Airy disk', 'Rayleigh criterion', 'MAR']),
                                ('K12-1 名詞（二）', ['Snellen', 'decimal acuity', 'logMAR', 'spatial frequency']),
                                ('K12-1 名詞（三）', ['contrast', 'PSF', 'MTF', 'cutoff frequency', 'contrast threshold', 'CSF',
                                                    'lateral inhibition', 'Pelli-Robson'])],
               ex=['看英文選中文', '看中文選英文縮寫'],
               cram=('⑧', ['diffraction', 'Airy disk', 'Rayleigh criterion', 'MAR', 'Snellen acuity', 'decimal acuity', 'logMAR',
                          'spatial frequency', 'contrast', 'PSF', 'MTF', 'cutoff frequency', 'contrast threshold', 'CSF',
                          'lateral inhibition', 'Pelli-Robson chart']),
               d3=[('final-c', 's1', ['diffraction', 'Airy disk', 'Rayleigh criterion', '艾里繞射圖案']), ('final-c', 's2', ['MAR', 'logMAR']),
                   ('final-c', 's3', ['spatial frequency']), ('final-c', 's4', ['PSF', 'MTF', 'cutoff frequency']),
                   ('final-c', 's5', ['CSF']),
                   ('final-c', 'gloss', ['diffraction', 'Airy disk', 'Rayleigh criterion', 'MAR', 'Snellen', 'logMAR',
                                         'spatial frequency', 'contrast', 'PSF', 'MTF', 'cutoff frequency', 'contrast threshold',
                                         'CSF', 'lateral inhibition', 'Pelli-Robson'])]),
 'K12-2': dict(les='l6', cards=[('K12-2', ['第一暗環'])], ex=['107 師特 37', '106 師高（花東補考）26'], cram=('⑨', ['第一暗環']),
               d3=[('final-c', 's1', ['第一暗環'])]),
 'K12-3': dict(les='l6', cards=[('K12-3', ['1° ＝ 60′'])], ex=['112 師高 33', '108 師高視光 1'], cram=('⑨', ['1° ＝ 60′']),
               d3=[('final-c', 's2', ['60′'])]),
 'K12-4': dict(les='l6', cards=[('K12-4', ['0.02'])], ex=['108 師高視光 11', '111 師高視光 2'], cram=('⑨', ['每字 0.02']),
               d3=[('final-c', 's2', ['0.02'])]),
 'K12-5': dict(les='l6', cards=[('K12-5', ['30 cpd', '60 cpd'])], ex=['113 師高視光 3', '107 師特視光 3'],
               cram=('⑨', ['30 cpd', '60 cpd']), d3=[('final-c', 's3', ['30', '60'])]),
 'K12-6': dict(les='l6', cards=[('K12-6', ['截止頻率', '調制轉換函式'])], ex=['MTF 算影像對比', 'PSF／MTF 英文敘述判斷'],
               cram=('⑨', ['MTF(fc) ＝ 0']), d3=[('final-c', 's4', ['截止頻率', 'MTF = 0 的頻率'])]),
 'K12-7': dict(les='l6', cards=[('K12-7', ['倒 U', '神經側抑制', 'Pelli-Robson'])], ex=['112 師高視光 6', '111 師高視光 1'],
               cram=('⑨', ['倒 U', '神經側抑制', 'Pelli-Robson']), d3=[('final-c', 's5', ['倒 U', '側抑制', 'Pelli'])]),
 'K12-8': dict(les='l6', cards=[('K12-8', ['第一型', '第二型', '第三型'])], ex=['109 師高視光 7', '108 師高視光 5'],
               cram=('⑨', ['第一型', '第二型', '第三型']), d3=[('final-c', 's5', ['三型'])]),
 'K12-9': dict(les='l6', cards=[('K10-1＝K12-9', ['2.5～3.0 mm'])], ex=['110 生普 5', '108 師高 1（針孔'],
               cram=('⑨', ['2.5～3.0 mm']), d3=[('final-c', 's4', ['2.5～3.0'])]),
 'R1': dict(les='l7', cards=[('R1 薄透鏡', ['V = U + P'])], ex=['老師期中考 第 12 題', '老師期中考補考 第 11 題'],
            cram=('⑩', ['V = U + P']), d3=[('final-d', 's1', ['V = U + P'])]),
 'R2': dict(les='l7', cards=[('R2 成像區域口訣', ['1 倍焦距', '2 倍焦距'])], ex=['老師期中考補考 第 12 題', '109 師高 26'],
            cram=('⑩', ['1 倍焦距分實虛、2 倍焦距分大小']), d3=[('final-d', 's1', ['焦距'])]),
 'R3': dict(les='l7', cards=[('R3 稜鏡（上）', ['δ ≈ (n − 1)·A', '100 cm']), ('R3 稜鏡（下）', ['Z = P × h', '公分'])],
            ex=['老師期中考 第 25 題', '108 師特 29', '106 師特 24'], cram=('⑩', ['δ ≈ (n − 1)A', '薄稜鏡近似', 'Z = P × h']),
            d3=[('final-d', 's3', ['δ ≈ (n − 1)A', '稜鏡效應']), ('final-b', 's2', ['稜鏡'])]),
 'R4': dict(les='l7', cards=[('R4 厚透鏡', ['Pv = Pe / (1 − d̄·P₁)', 'Pf = Pe / (1 − d̄·P₂)', '依期中範圍選的複習'])],
            ex=['老師期中考補考 第 20 題', '老師期中考 第 19 題'], cram=('⑩', ['Pv = Pe/(1 − d̄P₁)', 'Pf = Pe/(1 − d̄P₂)', '依期中範圍選的複習']),
            d3=[('final-d', 's2', ['Pv', 'Pf', '依期中範圍'])]),
}
NO3D_REASON = {'G1': '無（行政資訊）', 'G2': '無（行政資訊）', 'G3': '無（行政資訊）', 'G4': '無（行政資訊）',
               'K9-4': '無（讀書方法，非知識點）'}
EX_EXEMPT = {'G1': '行政資訊，不出例題', 'G2': '行政資訊，不出例題', 'G3': '行政資訊，不出例題', 'G4': '行政資訊，不出例題',
             'G5': '考試規則；依修訂說明 G5 維持 1 題', 'G6': '考試規則（名詞例題在 l6）',
             'K9-4': '讀書方法；用 1 題示範「照公式表列已知」'}
XMAP = {  # X 行：所在課（倒數第二步「🚫 不用花時間」）、3D 頁的 skip 行、總表 6 行中的哪一行
 'X6': ('l2', '電場', 'final-a', '電場', '- 單元六：'),
 'X8': ('l3', '微積分', 'final-a', '微積分', '- 單元八：'),
 'X9': ('l4', '繁複', 'final-a', '繁複', '- 單元九：'),
 'X11': ('l5', '阿貝數表', 'final-b', '阿貝數表', '- 單元十一：'),
 'X12': ('l6', '3438', 'final-c', '3438', '- 單元十二：'),
 'XR': ('l7', '光闌', 'final-d', '光闌', '- 幾何光學：'),
}
ORDER_K = ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'K6-1', 'K6-2', 'K6-3', 'K7-1', 'K8-1', 'K8-2', 'K9-1', 'K9-2', 'K9-3', 'K9-4',
           'K10-1', 'K11-1', 'K11-2', 'K11-3', 'K11-4', 'K11-5', 'K11-6', 'K12-1', 'K12-2', 'K12-3', 'K12-4', 'K12-5',
           'K12-6', 'K12-7', 'K12-8', 'K12-9', 'R1', 'R2', 'R3', 'R4']
ORDER_X = ['X6', 'X8', 'X9', 'X11', 'X12', 'XR']

# ---------------------------------------------------------------- 工具
ERR = []


def card_text(s):
    return (s.get('title', '') + '\n' + '\n'.join(s.get('body', [])))


def ex_text(s):
    return s.get('title', '') + '\n' + s.get('problem', '') + '\n' + '\n'.join(s.get('steps', []))


def ex_src(s):
    """例題出處：優先題幹結尾的括號說明，否則用標題。"""
    m = re.findall(r'（([^（）]*(?:自編|年|題|期中|課堂)[^（）]*)）', s.get('problem', ''))
    t = s.get('title', '')
    return (m[-1] if m else t).replace('|', '／')


def cram_cards():
    out = []
    n = 0
    for i, s in enumerate(CRAM['steps']):
        if s['type'] == 'card':
            n += 1
            out.append((i, n, s))
    return out


CRAM_CARDS = cram_cards()


def find_cram(prefix):
    for i, n, s in CRAM_CARDS:
        if s['title'].startswith(prefix):
            return i, n, s
    return None


def sec_text(p, sid):
    if sid == 'gloss':
        return EXTRA.get((p, 'gloss'), '')
    return SEC[(p, sid)]['text'] if (p, sid) in SEC else ''


def step_hit(p, sid, kw):
    if sid == 'gloss':
        return '名詞必背表'
    sec = SEC[(p, sid)]
    hits = [str(i + 1) for i, t in enumerate(sec['steps']) if kw in t]
    if hits:
        return '步驟 ' + '、'.join(hits)
    return '整格（標題／重點／公式）'


# ---------------------------------------------------------------- 表一：考點
rows, d3_of_cell = [], {}
for code in ORDER_K:
    info, mp = KP.get(code), MAP[code]
    ok, why = True, []
    if info is None:
        ok = False; why.append('考點清單找不到 ' + code)
        info = {'desc': '?', 'level': '?', 'src': '?'}
    les = LES[mp['les']]
    st = les['steps']
    # 文字課卡片
    locs = []
    for tpart, kws in mp['cards']:
        hit = [(i, s) for i, s in enumerate(st) if s['type'] == 'card' and tpart in s.get('title', '')]
        if not hit:
            ok = False; why.append('%s 沒有標題含「%s」的卡片' % (mp['les'], tpart)); continue
        i, s = hit[0]
        miss = [k for k in kws if k not in card_text(s)]
        if miss:
            ok = False; why.append('卡片「%s」沒命中 %s' % (s['title'], miss))
        locs.append('%s 步驟 %d〈%s〉' % (mp['les'], i + 1, s['title']))
    # 例題
    exs = []
    for e in mp['ex']:
        hit = [(i, s) for i, s in enumerate(st) if s['type'] == 'example' and e in ex_text(s)]
        if not hit:
            ok = False; why.append('%s 找不到例題「%s」' % (mp['les'], e)); continue
        i, s = hit[0]
        exs.append('%s（%s 步驟 %d）' % (ex_src(s), mp['les'], i + 1))
    need = 1 if code in ('G5', 'K9-4') else (0 if code in EX_EXEMPT else 2)
    if len(exs) < need:
        ok = False; why.append('例題只有 %d 題（需要 %d）' % (len(exs), need))
    # 必背總表
    cp, ckw = mp['cram']
    c = find_cram(cp)
    if not c:
        ok = False; why.append('總表找不到卡「%s」' % cp); cram_loc = '—'
    else:
        i, n, s = c
        miss = [k for k in ckw if k not in card_text(s)]
        if miss:
            ok = False; why.append('總表卡「%s」沒命中 %s' % (s['title'], miss))
        cram_loc = '總表第 %d 張〈%s〉（l8 步驟 %d）' % (n, s['title'], i + 1)
    # 3D
    d3 = mp.get('d3')
    if d3 is None:
        d3loc = NO3D_REASON.get(code)
        if not d3loc:
            ok = False; why.append('沒有 3D 也沒有理由'); d3loc = '—'
    else:
        parts = []
        for p, sid, kws in d3:
            txt = sec_text(p, sid)
            if not txt:
                ok = False; why.append('%s 找不到 %s' % (p, sid)); continue
            miss = [k for k in kws if k not in txt]
            if miss:
                ok = False; why.append('%s %s 沒命中 %s' % (p, sid, miss))
            if sid == 'gloss':
                parts.append('%s 名詞必背表' % p)
            else:
                parts.append('%s %s〈%s〉%s' % (p, sid, SEC[(p, sid)]['title'], step_hit(p, sid, kws[0])))
                d3_of_cell.setdefault((p, sid), []).append(code)
        d3loc = '；'.join(parts)
    if code in EX_EXEMPT and len(exs) < 2:
        exs_disp = exs + ['（例外：%s）' % EX_EXEMPT[code]]
    else:
        exs_disp = exs
    while len(exs_disp) < 2:
        exs_disp.append('—')
    if not ok:
        ERR.append((code, why))
    rows.append([code, info['desc'], '%s｜%s' % (info['level'], info['src']), '<br>'.join(locs), cram_loc,
                 exs_disp[0], '<br>'.join(exs_disp[1:]), d3loc, '✅' if ok else '❌'])

# ---------------------------------------------------------------- 表一（續）：X 行、表三
xrows, t3 = [], []
nope_total = find_cram('🚫 不用花時間（總表）')
for code in ORDER_X:
    lid, lkw, page, pkw, cline = XMAP[code]
    info = KP.get(code, {'desc': '?', 'level': '?', 'src': '?'})
    ok, why = True, []
    st = LES[lid]['steps']
    sec2 = st[-2]
    if not (sec2['type'] == 'card' and sec2['title'].startswith('🚫 不用花時間') and lkw in card_text(sec2)):
        ok = False; why.append('%s 倒數第二步不是含「%s」的 🚫 卡' % (lid, lkw))
    skip = EXTRA.get((page, 'skip'), '')
    if pkw not in skip:
        ok = False; why.append('%s 頁尾 skip 沒有「%s」' % (page, pkw))
    tline = '—'
    if nope_total:
        i, n, s = nope_total
        lines = [b for b in s['body'] if b.startswith(cline)]
        if len(lines) != 1 or lkw not in lines[0]:
            ok = False; why.append('總表 🚫 卡沒有「%s」那一行' % cline)
        tline = '總表第 %d 張〈%s〉「%s」行' % (n, s['title'], cline[2:-1])
    else:
        ok = False; why.append('總表沒有 🚫 卡')
    if not ok:
        ERR.append((code, why))
    loc = '%s 步驟 %d〈%s〉' % (lid, len(st) - 1, sec2['title'])
    xsrc = info['src'] if info['src'] != '同上' else '見左欄括號（考點清單寫「同上」）'
    xrows.append([code, info['desc'].replace('不用花時間：', ''), xsrc, loc, tline, '—', '—',
                  '%s 頁尾「🚫 不用花時間」' % page, '✅' if ok else '❌'])
    t3.append([code, loc, '%s 頁尾 `p.skip`' % page, tline, '✅' if ok else '❌'])

# ---------------------------------------------------------------- 表二：3D 每一格
t2 = []
for (p, sid), sec in SEC.items():
    codes = d3_of_cell.get((p, sid), [])
    ok = bool(codes) and len(sec['ex']) == 2
    if not codes:
        ERR.append(('%s %s' % (p, sid), ['這一格沒有對應任何考點']))
    if len(sec['ex']) != 2:
        ERR.append(('%s %s' % (p, sid), ['例題 %d 題（每格應 2 題）' % len(sec['ex'])]))
    t2.append([p, sid, sec['title'], str(len(sec['steps'])) if sec['steps'] else '1（不分步）', str(len(sec['ex'])),
               '、'.join(dict.fromkeys(codes)), '✅' if ok else '❌'])
if len(SEC) != 19:
    ERR.append(('3D', ['格數 %d，應為 19' % len(SEC)]))

# ---------------------------------------------------------------- 輸出
def md_table(head, body):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    for r in body:
        out.append('| ' + ' | '.join(str(x).replace('\n', ' ').replace('|', '／') if i < len(r) else '' for i, x in enumerate(r)) + ' |')
    return out


def esc_row(r):
    return [str(x).replace('|', '／') for x in r]


uniq = [c for c in ORDER_K if not c.startswith('G') and c not in ('K12-9', 'K11-6')]
# 分類（考點清單 2026-12-06 微調）：R4＝依期中範圍選的複習、K9-4＝老師的準備建議，都不算「老師點名會考／要記」，但仍要有位置
REVIEW, ADVICE = ['R4'], ['K9-4']
named = [c for c in uniq if c not in REVIEW + ADVICE]
cov_named = [r for r in rows if r[0] in named and r[-1] == '✅']
cov_review = [r for r in rows if r[0] in REVIEW and r[-1] == '✅']
cov_advice = [r for r in rows if r[0] in ADVICE and r[-1] == '✅']
cov_k = [r for r in rows if r[0] in uniq and r[-1] == '✅']
cov_g = [r for r in rows if r[0].startswith('G') and r[-1] == '✅']
cov_x = [r for r in xrows if r[-1] == '✅']

L = []
L.append('# 期末考點總整理｜覆蓋檢核表')
L.append('')
L.append('> 本檔由 `python tools/final-exam-qa/coverage.py` 產生，**不要手改**。✅／❌ 由腳本實際到檔案裡比對判定：')
L.append('> 文字課卡片命中關鍵字、例題存在（≥2 題；G 類與 K9-4 例外）、必背總表卡命中關鍵字、3D 格命中關鍵字。')
L.append('> 資料來源：組好的 `content/learn/physopt/physopt-final-review.json`、`lab/physopt/final-a～d.html`；考點一句話／等級／出處直接讀 `考點清單.md`。')
L.append('> 步驟序號 1 起算（課內第幾步）；3D「步驟 N」＝該格小步驟第 N 步，「整格」＝關鍵字在標題、重點或公式，不在某一小步。')
L.append('')
L.append('## 表一：考點 → 單元內位置')
L.append('')
head1 = ['編號', '考點一句話', '老師等級與出處', '文字課位置', '必背表位置', '例題 1', '例題 2', '3D 位置', '狀態']
L += md_table(head1, [esc_row(r) for r in rows])
L.append('')
L.append('不用花時間（X）6 行：')
L.append('')
L += md_table(head1, [esc_row(r) for r in xrows])
L.append('')
L.append('註：K10-1 與 K12-9、K11-6 與 R3 依考點清單是同一內容兩處出現，各列一列、統計時不重複計。')
L.append('')
L.append('## 表二：3D 每一格 → 考點')
L.append('')
L += md_table(['頁', '格', '標題', '步驟數', '例題數', '對應考點', '狀態'], [esc_row(r) for r in t2])
L.append('')
L.append('（另：final-c 頁的「📖 中英名詞對照必背表」不是格，覆蓋 G6、K12-1 的 16 個名詞。）')
L.append('')
L.append('## 表三：「🚫 不用花時間」出現在哪')
L.append('')
L += md_table(['編號', '文字課（該課倒數第二步）', '3D 頁尾', '必背總表', '狀態'], [esc_row(r) for r in t3])
L.append('')
L.append('## 覆蓋率與已知限制')
L.append('')
L.append('- 老師點名會考／要記的考點（K／R，扣掉 K12-9＝K10-1、K11-6＝R3 兩條重複，也不含下面 R4、K9-4）：%d 條，已覆蓋 %d 條（%.0f%%）。' % (len(named), len(cov_named), 100.0 * len(cov_named) / len(named)))
L.append('- 依期中範圍選的複習（R4 厚透鏡三個屈光力，老師期末沒有點名）：%d 條，已有位置 %d 條。' % (len(REVIEW), len(cov_review)))
L.append('- 老師的準備建議（K9-4 自己整理公式表，不是考點）：%d 條，已有位置 %d 條。' % (len(ADVICE), len(cov_advice)))
L.append('- 以上 K／R 合計 %d 條，全部有位置 %d 條。' % (len(uniq), len(cov_k)))
L.append('- 考試規則（G）：%d 條，已覆蓋 %d 條；不用花時間（X）：%d 行，三處都找到 %d 行。' % (6, len(cov_g), 6, len(cov_x)))
L.append('- 表一共 %d 列考點＋%d 列 X；3D 共 %d 格，每格例題數與對應考點見表二。' % (len(rows), len(xrows), len(SEC)))
L.append('- 腳本檢查的是「位置與關鍵字存在」，不是答案正確性；答案正確性見各片段 `tools/final-exam-qa/verify/*.py`（ALL OK）與盲解驗算紀錄。')
L.append('- 關鍵字比對是字串比對：卡片改寫用字時，MAP 裡的關鍵字要一起改，否則會報 ❌（這是預期的提醒，不是內容錯）。')
L.append('- 例外：G1～G4、G6 是行政資訊／考試規則，不配例題；G5 依修訂說明 1 題；K9-4 是老師的準備建議（讀書方法），用 1 題示範。G1～G4、K9-4 沒有 3D。')
L.append('- K10-1（單元十）沒有逐字稿，只有單元十二課堂再強調的一點，所以和 K12-9 同一張卡、同一格。')
if ERR:
    L.append('')
    L.append('## ❌ 未通過')
    for code, why in ERR:
        L.append('- %s：%s' % (code, '；'.join(why)))
text = '\n'.join(L) + '\n'
assert '???' not in text and '�' not in text
io.open(OUT, 'w', encoding='utf-8', newline='\n').write(text)

print('表一 %d 列（G %d／K・R %d）＋ X %d 列；3D %d 格' % (len(rows), 6, len(rows) - 6, len(xrows), len(SEC)))
print('老師點名會考／要記 %d/%d；依期中範圍選的複習（R4）%d/%d；準備建議（K9-4）%d/%d；K／R 合計 %d/%d；G %d/6；X %d/6' % (
    len(cov_named), len(named), len(cov_review), len(REVIEW), len(cov_advice), len(ADVICE), len(cov_k), len(uniq), len(cov_g), len(cov_x)))
print('->', os.path.relpath(OUT, ROOT))
if ERR:
    for code, why in ERR:
        print('❌', code, '；'.join(why))
    sys.exit(1)
print('ALL OK')
