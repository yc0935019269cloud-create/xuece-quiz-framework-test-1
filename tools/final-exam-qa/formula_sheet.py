# -*- coding: utf-8 -*-
"""公式總整理：把 tools/final-exam-qa/formula/*.json 片段做成一個獨立網頁＋核對用清單。

用法：
  python tools/final-exam-qa/formula_sheet.py [--allow-missing] [--src 資料夾] [--out 網頁.html] [--md 清單.md] [--check]
- 片段順序固定：00-teacher、u6、u7、u8、u9、u10、u11、u12（格式見 .workers/formula-sheet/spec.md）。
- --allow-missing：缺片段時略過（只給製作中使用，不能當完成檢查）。
- --check：只驗證，不寫檔。
輸出：lab/physopt/formula-sheet.html（單一頁面，CSS／JS 內嵌、不連外、file:// 可開）
      docs/期末考點總整理/公式清單.md（給人與審查模型逐條核對）
"""
import argparse, html, io, json, os, re, sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'tools', 'final-exam-qa', 'formula')
OUT = os.path.join(ROOT, 'lab', 'physopt', 'formula-sheet.html')
MD = os.path.join(ROOT, 'docs', '期末考點總整理', '公式清單.md')

# (section, 檔名, id 前綴, 目錄列文字, 目錄列 aria-label)
SECTIONS = [
    ('teacher', '00-teacher', 'T-', '★ 老師說會考', '老師說會考的公式'),
    ('u6', 'u6', 'u6-', '六', '單元六'),
    ('u7', 'u7', 'u7-', '七', '單元七'),
    ('u8', 'u8', 'u8-', '八', '單元八'),
    ('u9', 'u9', 'u9-', '九', '單元九'),
    ('u10', 'u10', 'u10-', '十', '單元十'),
    ('u11', 'u11', 'u11-', '十一', '單元十一'),
    ('u12', 'u12', 'u12-', '十二', '單元十二'),
]
KINDS = {'formula': '', 'number': '必背數字', 'rule': '規則'}
STAR_TXT = {3: ('★★★', '老師說會考'), 2: ('★★', '老師說要記'), 1: ('★', '稍微記')}
REQUIRED = ['id', 'kind', 'name', 'html', 'plain', 'symbols', 'use', 'trap', 'source']
TEXT_FIELDS = ['name', 'symbols', 'sign', 'use', 'trap', 'source', 'kp', 'teacher', 'note']
MAX_LINES = 3
CJK = re.compile(r'[㐀-鿿豈-﫿]{2,}')


class FormulaHTML(HTMLParser):
    """只允許 i／b／sub／sup／br／span.fr（裡面剛好兩個 span）；標籤要配對。"""
    SIMPLE = {'i', 'b', 'sub', 'sup'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.errs = [], []   # stack 元素：[tag, kind, 子 span 數, 有沒有直接文字]

    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1] if self.stack else None
        if tag == 'br':
            if attrs: self.errs.append('<br> 不可有屬性')
            if parent and parent[1] == 'fr': self.errs.append('span.fr 裡只能直接放兩個 span')
            return
        if tag in self.SIMPLE:
            if attrs: self.errs.append('<%s> 不可有屬性' % tag)
            if parent and parent[1] == 'fr': self.errs.append('span.fr 裡只能直接放兩個 span')
            self.stack.append([tag, tag, 0, False]); return
        if tag == 'span':
            if attrs == [('class', 'fr')]:
                if parent and parent[1] == 'fr': self.errs.append('span.fr 裡只能直接放兩個 span')
                self.stack.append([tag, 'fr', 0, False]); return
            if not attrs:
                if not parent or parent[1] != 'fr':
                    self.errs.append('沒有 class 的 <span> 只能當 span.fr 的分子／分母')
                else:
                    parent[2] += 1
                self.stack.append([tag, 'part', 0, False]); return
            self.errs.append('<span> 只能寫 class="fr"（或分子／分母的無屬性 span）：%r' % (attrs,));
            self.stack.append([tag, 'bad', 0, False]); return
        self.errs.append('不允許的標籤 <%s>' % tag)

    def handle_startendtag(self, tag, attrs):
        if tag == 'br' and not attrs: return
        self.errs.append('不允許的自閉合標籤 <%s/>' % tag)

    def handle_endtag(self, tag):
        if tag == 'br': self.errs.append('</br> 不合法'); return
        if not self.stack or self.stack[-1][0] != tag:
            self.errs.append('標籤沒有配對：</%s>' % tag); return
        el = self.stack.pop()
        if el[1] == 'fr' and el[2] != 2: self.errs.append('span.fr 要剛好兩個 span（分子、分母），現在 %d 個' % el[2])
        if el[1] == 'fr' and el[3]: self.errs.append('span.fr 裡不能有 span 以外的文字')

    def handle_data(self, data):
        if self.stack and self.stack[-1][1] == 'fr' and data.strip(): self.stack[-1][3] = True

    def close_check(self):
        self.close()
        if self.stack: self.errs.append('標籤沒有關閉：%s' % ', '.join('<%s>' % s[0] for s in self.stack))
        return self.errs


def check_html(line):
    if '<' in re.sub(r'</?[a-zA-Z][^<>]*>', '', line):
        return ['有不成對的「<」（文字裡的小於請寫 &lt;）']
    p = FormulaHTML(); p.feed(line); errs = p.close_check()
    text = re.sub(r'<[^>]+>', '', line)
    if not text.strip(): errs.append('公式是空的')
    if re.search(r'[\u2080-\u209c\u1d62-\u1d6a]', text): errs.append('html 欄不要用 Unicode 下標字元（請用 <sub>）')
    return errs


def load_sections(src, allow_missing):
    out, errs, ids = [], [], {}
    for sec, fn, prefix, nav, navlabel in SECTIONS:
        path = os.path.join(src, fn + '.json')
        if not os.path.exists(path):
            if allow_missing:
                print('skip (missing):', fn + '.json'); continue
            errs.append('缺少片段：%s' % path); continue
        raw = io.open(path, encoding='utf-8').read()
        W = fn + '.json'
        if '???' in raw or '\ufffd' in raw:
            errs.append('%s：有「???」或「�」亂碼' % W)
        try:
            d = json.loads(raw)
        except Exception as e:
            errs.append('%s：JSON 解析失敗：%s' % (W, e)); continue
        if d.get('section') != sec: errs.append('%s：section 應為 %r，現在是 %r' % (W, sec, d.get('section')))
        if not isinstance(d.get('title'), str) or not d['title'].strip(): errs.append('%s：缺少 title' % W)
        for k in ('lead', 'skipLine'):
            if k in d and not isinstance(d[k], str): errs.append('%s：%s 必須是字串' % (W, k))
        groups = d.get('groups')
        if not isinstance(groups, list) or not groups:
            errs.append('%s：groups 必須是非空陣列' % W); continue
        for gi, g in enumerate(groups):
            GW = '%s groups[%d]' % (W, gi)
            if not isinstance(g.get('name'), str) or not g['name'].strip(): errs.append('%s：缺少 name' % GW)
            items = g.get('items')
            if not isinstance(items, list) or not items:
                errs.append('%s：items 必須是非空陣列' % GW); continue
            for it in items:
                IW = '%s %s' % (W, it.get('id', '?'))
                for k in REQUIRED:
                    if k == 'symbols' and it.get('kind') in ('rule', 'number') and 'symbols' not in it: continue   # 規則／必背數字可以沒有符號
                    v = it.get(k)
                    if v is None or (isinstance(v, (str, list)) and not v):
                        errs.append('%s：缺少必要欄位 %s' % (IW, k))
                iid = it.get('id')
                if isinstance(iid, str):
                    if not iid.startswith(prefix): errs.append('%s：id 前綴應為 %s' % (IW, prefix))
                    if iid in ids: errs.append('%s：id 重複（也在 %s）' % (IW, ids[iid]))
                    ids[iid] = W
                if it.get('kind') not in KINDS: errs.append('%s：kind 只能是 formula／number／rule' % IW)
                for k in TEXT_FIELDS:
                    if k in it and not isinstance(it[k], str): errs.append('%s：%s 必須是字串' % (IW, k))
                h, pl = it.get('html'), it.get('plain')
                if not isinstance(h, list) or not isinstance(pl, list) or not all(isinstance(x, str) for x in (h or []) + (pl or [])):
                    errs.append('%s：html／plain 必須是字串陣列' % IW)
                else:
                    if len(h) != len(pl): errs.append('%s：html %d 行、plain %d 行，行數要相同' % (IW, len(h), len(pl)))
                    if len(h) > MAX_LINES: errs.append('%s：最多 %d 行式子，現在 %d 行（請拆成另一條）' % (IW, MAX_LINES, len(h)))
                    for li, line in enumerate(h):
                        for e in check_html(line): errs.append('%s：html[%d] %s' % (IW, li, e))
                    for li, line in enumerate(pl):
                        if not line.strip(): errs.append('%s：plain[%d] 是空的' % (IW, li))
                star = it.get('star', 0)
                if type(star) is not int or star not in (0, 1, 2, 3): errs.append('%s：star 只能是 0～3' % IW); star = 0
                skip = it.get('skip', False)
                if not isinstance(skip, bool): errs.append('%s：skip 必須是 true／false' % IW)
                if star > 0 and not (isinstance(it.get('teacher'), str) and it['teacher'].strip()):
                    errs.append('%s：star>0 一定要有 teacher（老師原話與出處）' % IW)
                if skip and not (isinstance(it.get('teacher'), str) and it['teacher'].strip()):
                    errs.append('%s：skip=true 要在 teacher 寫老師說不用背的出處' % IW)
                if skip and star > 0: errs.append('%s：skip=true 不能同時有 star' % IW)
        d['_nav'], d['_navlabel'], d['_file'] = nav, navlabel, W
        out.append(d)
    return out, errs


# ---------------- 網頁 ----------------
E = lambda s: html.escape(s or '', quote=True)


def sym_html(s):
    parts = [p.strip() for p in re.split(r'[；;]', s) if p.strip()]
    out = []
    for p in parts:
        m = re.match(r'^([^：:]{1,24})[：:](.*)$', p)
        if m: out.append('<span class="sym"><b>%s</b><span class="sc">：</span>%s</span>' % (E(m.group(1).strip()), E(m.group(2).strip())))
        else: out.append('<span class="sym">%s</span>' % E(p))
    return ''.join(out)


def search_text(it):
    return ' '.join([it.get('name', ''), ' '.join(it.get('plain', [])), it.get('symbols', ''), it.get('use', ''), it.get('kp', '')]).lower()


def card_html(it, teacher_sec):
    star, skip, kind = it.get('star', 0), bool(it.get('skip')), it['kind']
    cls = ['card', 'k-' + kind]
    if star: cls += ['star', 's%d' % star]
    if skip: cls.append('skip')
    badges = []
    if star:
        st, lab = STAR_TXT[star]
        badges.append('<span class="badge badge-star b%d" title="%s"><span class="bs" aria-hidden="true">%s</span>%s</span>' % (star, lab, st, lab))
    if skip:
        badges.append('<span class="badge badge-skip" title="老師說不用背">🚫 老師說不用背</span>')
    if it.get('kp'):
        badges.append('<span class="kp">%s</span>' % E(it['kp']))
    kind_lab = KINDS[kind]
    head = '<header class="card-h">%s<h4 class="card-t">%s</h4>%s</header>' % (
        '<span class="kind">%s</span>' % kind_lab if kind_lab else '',
        E(it['name']), '<span class="badges">%s</span>' % ''.join(badges) if badges else '')
    # 含中文的一行（敘述句）可以換行；純算式不換行、太長就在框內橫向捲動
    lines = ''.join('<span class="fl%s">%s</span>' % (' tx' if CJK.search(re.sub(r'<[^>]+>', '', l)) else '', l) for l in it['html'])
    formula = '<div class="formula" role="math" aria-label="%s" tabindex="0">%s</div>' % (E('；'.join(it['plain'])), lines)
    rows = ['<div class="m-sym"><dt>符號</dt><dd>%s</dd></div>' % sym_html(it['symbols'])] if it.get('symbols') else []
    if it.get('sign'): rows.append('<div class="m-sign"><dt>正負號</dt><dd>%s</dd></div>' % E(it['sign']))
    rows.append('<div class="m-use"><dt>何時用</dt><dd>%s</dd></div>' % E(it['use']))
    rows.append('<div class="m-trap"><dt>⚠ 易錯</dt><dd>%s</dd></div>' % E(it['trap']))
    if it.get('note'): rows.append('<div class="m-note"><dt>補充</dt><dd>%s</dd></div>' % E(it['note']))
    tail = ''
    if it.get('teacher'):
        tail += '<p class="tch%s">%s</p>' % (' tch-skip' if skip else '', E(it['teacher']))
    tail += '<p class="src">出處：%s</p>' % E(it['source'])
    return ('<article class="%s" id="c-%s" data-star="%d" data-skip="%d" data-q="%s">'
            '<div class="card-l">%s%s</div><div class="card-r"><dl class="meta">%s</dl>%s</div></article>') % (
        ' '.join(cls), E(it['id']), star, 1 if skip else 0, E(search_text(it)), head, formula, ''.join(rows), tail)


def section_html(d):
    sec = d['section']; teacher = sec == 'teacher'
    n = sum(len(g['items']) for g in d['groups'])
    hid = 'h-' + sec
    out = ['<section class="sec%s" id="sec-%s" aria-labelledby="%s" data-sec="%s">' % (' teacher' if teacher else '', sec, hid, sec)]
    out.append('<h2 class="sec-h" id="%s"><span class="sec-t">%s</span><span class="sec-n">%d 條</span></h2>' % (hid, E(d['title']), n))
    if d.get('lead'): out.append('<p class="lead">%s</p>' % E(d['lead']))
    for g in d['groups']:
        out.append('<div class="grp"><h3 class="grp-h">%s</h3><div class="cards">%s</div></div>' % (
            E(g['name']), ''.join(card_html(it, teacher) for it in g['items'])))
    if d.get('skipLine'): out.append('<p class="skipline"><span aria-hidden="true">🚫</span> %s</p>' % E(d['skipLine']))
    out.append('</section>')
    return ''.join(out)


CSS = r"""
:root { --bg:#0b1020; --panel:#141b33; --panel2:#1b2444; --line:#2b3763; --text:#eef2ff; --dim:#9aa7cc; --gold:#ffd166; --cyan:#6ee7ff; --red:#ff7b7b; --green:#7bed9f; --violet:#b9a2ff; --stick: 96px; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text); font: 15.5px/1.6 "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", system-ui, sans-serif; -webkit-text-size-adjust: 100%; overflow-x: hidden; }
button, input { font: inherit; color: inherit; }
.wrap { max-width: 1240px; margin: 0 auto; padding: 0 16px; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
/* 頂部（標題列＋目錄列一起黏在上面） */
.stick { position: sticky; top: 0; z-index: 20; background: rgba(11,16,32,.96); border-bottom: 1px solid var(--line); backdrop-filter: blur(6px); }
.top { display: flex; align-items: center; gap: 10px; padding: 8px 0; }
.top h1 { flex: 1; min-width: 0; margin: 0; font-size: 19px; letter-spacing: .04em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.top h1 small { margin-left: 8px; font-size: 13px; font-weight: 400; color: var(--dim); letter-spacing: 0; }
.btn { flex: none; border: 1px solid var(--line); background: var(--panel2); color: var(--text); border-radius: 10px; padding: 6px 12px; cursor: pointer; white-space: nowrap; line-height: 1.4; }
.btn:hover, .btn:focus-visible { border-color: var(--cyan); }
:focus-visible { outline: 2px solid var(--cyan); outline-offset: 2px; }
.toc { display: flex; gap: 6px; padding: 0 0 8px; overflow-x: auto; scrollbar-width: none; overscroll-behavior-x: contain; }
.toc::-webkit-scrollbar { display: none; }
.toc a { flex: none; display: inline-flex; align-items: baseline; gap: 5px; color: var(--dim); text-decoration: none; border: 1px solid var(--line); border-radius: 999px; padding: 2px 12px; font-size: 14px; line-height: 1.6; }
.toc a .w { font-size: 12px; }
.toc a .c { font-size: 11.5px; opacity: .75; font-variant-numeric: tabular-nums; }
.toc a:hover { color: var(--text); border-color: var(--cyan); }
.toc a.t { color: var(--gold); border-color: rgba(255,209,102,.55); }
.toc a.on { color: #1b1300; background: var(--gold); border-color: var(--gold); font-weight: 700; }
.toc a.empty { opacity: .4; }
/* 說明與工具 */
.hero { padding: 16px 0 4px; }
.hero p { margin: 0; color: var(--dim); font-size: 14.5px; }
.legend { display: flex; flex-wrap: wrap; gap: 6px 14px; margin: 8px 0 0; font-size: 13px; color: var(--dim); }
.legend span { white-space: nowrap; }
.tools { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 12px 0 4px; }
.search { flex: 1 1 260px; min-width: 0; display: flex; align-items: center; gap: 6px; border: 1px solid var(--line); background: var(--panel); border-radius: 10px; padding: 0 10px; }
.search:focus-within { border-color: var(--cyan); }
.search input { flex: 1; min-width: 0; border: 0; background: transparent; padding: 7px 0; outline: none; }
.search input::placeholder { color: #6f7ca3; }
.tg[aria-pressed="true"] { background: var(--gold); border-color: var(--gold); color: #1b1300; font-weight: 700; }
.count { font-size: 13px; color: var(--dim); font-variant-numeric: tabular-nums; white-space: nowrap; }
.none { margin: 18px 0; padding: 18px; border: 1px dashed var(--line); border-radius: 12px; text-align: center; color: var(--dim); }
/* 大標 */
.part { margin: 26px 0 0; padding: 0 0 6px; font-size: 15px; font-weight: 700; color: var(--dim); letter-spacing: .08em; border-bottom: 1px solid var(--line); }
.part b { color: var(--text); font-size: 17px; margin-left: 6px; letter-spacing: .02em; }
.sec { margin: 18px 0 0; scroll-margin-top: var(--stick); }
.sec-h { display: flex; align-items: baseline; gap: 10px; margin: 0 0 4px; font-size: 21px; line-height: 1.35; }
.sec-h .sec-t { min-width: 0; overflow-wrap: anywhere; }
.sec-n { flex: none; font-size: 13px; font-weight: 400; color: var(--dim); }
.lead { margin: 0 0 6px; color: var(--dim); font-size: 14px; }
.grp { margin: 12px 0 0; }
.grp-h { display: flex; align-items: center; gap: 10px; margin: 0 0 8px; font-size: 14.5px; color: var(--cyan); letter-spacing: .04em; }
.grp-h::after { content: ""; flex: 1; height: 1px; background: var(--line); }
.cards { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.skipline { margin: 12px 0 0; padding: 8px 12px; border-left: 4px solid var(--red); background: rgba(255,123,123,.07); border-radius: 0 10px 10px 0; color: var(--dim); font-size: 14px; overflow-wrap: anywhere; }
/* 老師說會考：最醒目 */
.sec.teacher { padding: 14px 14px 16px; border: 1px solid rgba(255,209,102,.6); border-radius: 16px; background: linear-gradient(180deg, rgba(255,209,102,.10), rgba(255,209,102,.02) 160px), var(--panel); }
.sec.teacher .sec-h { color: var(--gold); font-size: 23px; }
.sec.teacher .grp-h { color: var(--gold); }
.sec.teacher .cards { grid-template-columns: minmax(0, 1fr); }
.sec.teacher .card { display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); gap: 0 16px; border-color: rgba(255,209,102,.35); }
.sec.teacher .formula { font-size: clamp(18px, 1.1vw + 12px, 24px); }
/* 卡片 */
.card { min-width: 0; padding: 10px 12px 9px; background: var(--panel); border: 1px solid var(--line); border-radius: 12px; overflow-wrap: anywhere; }
.card.star { border-left: 4px solid var(--gold); }
.card.skip { opacity: .6; border-style: dashed; }
.card.skip .formula { background: rgba(27,36,68,.55); }
.card-l, .card-r { min-width: 0; }
.card-h { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 8px; margin: 0 0 6px; }
.card-t { margin: 0; font-size: 16px; line-height: 1.4; flex: 1 1 auto; min-width: 0; }
.kind { flex: none; font-size: 11.5px; padding: 0 6px; border-radius: 6px; border: 1px solid var(--violet); color: var(--violet); line-height: 1.6; }
.badges { display: inline-flex; flex-wrap: wrap; gap: 4px 6px; align-items: center; }
.badge { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; line-height: 1.55; padding: 0 8px; border-radius: 999px; white-space: nowrap; }
.badge-star { color: #1b1300; background: var(--gold); font-weight: 700; }
.badge-star.b2 { background: rgba(255,209,102,.82); }
.badge-star.b1 { background: transparent; color: var(--gold); border: 1px solid var(--gold); font-weight: 600; }
.badge-skip { color: #c9cfe2; background: #3a4262; }
.kp { font-size: 11.5px; color: var(--dim); border: 1px solid var(--line); border-radius: 6px; padding: 0 5px; font-variant-numeric: tabular-nums; }
.formula { margin: 0 0 8px; padding: 9px 10px; background: var(--panel2); border-radius: 10px; font-family: "Cambria Math", "STIX Two Math", "Times New Roman", serif; font-size: clamp(16.5px, .7vw + 12px, 21px); line-height: 1.45; overflow-x: auto; overflow-y: hidden; overflow-wrap: normal; scrollbar-width: thin; -webkit-overflow-scrolling: touch; }
.formula .fl { display: block; width: max-content; margin: 0 auto; white-space: nowrap; }
.formula .fl + .fl { margin-top: 6px; }
.formula .fl.tx { width: auto; max-width: 100%; white-space: normal; text-align: center; overflow-wrap: anywhere; }
.k-rule .formula .fl.tx { text-align: left; }
.formula i { font-style: italic; }
/* 規則／口訣：是一句話，不是算式 → 一般字體、可以換行、靠左 */
.k-rule .formula { font: 15px/1.6 "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", system-ui, sans-serif; overflow-x: visible; overflow-wrap: anywhere; }
.k-rule .formula .fl { width: auto; margin: 0; white-space: normal; padding-left: 1.1em; text-indent: -1.1em; }
.k-rule .formula .fl::before { content: "▸ "; color: var(--violet); }
.k-rule .formula i { font-family: "Cambria Math", "STIX Two Math", "Times New Roman", serif; }
.sec.teacher .k-rule .formula { font-size: 15.5px; }
.formula b { color: var(--gold); }
.fr { display: inline-flex; flex-direction: column; vertical-align: middle; text-align: center; margin: 0 .15em; line-height: 1.15; }
.fr > span:first-child { border-bottom: 1.5px solid currentColor; padding: 0 .25em .06em; }
.fr > span:last-child { padding: .06em .25em 0; }
.meta { margin: 0; display: grid; gap: 3px; font-size: 14px; line-height: 1.55; }
.meta > div { display: grid; grid-template-columns: 4.6em minmax(0, 1fr); gap: 8px; }
.meta dt { color: var(--dim); font-size: 12.5px; padding-top: 1px; white-space: nowrap; }
.meta dd { margin: 0; min-width: 0; }
.sym { display: inline; }
.sym + .sym::before { content: "；"; color: var(--dim); }
.sym .sc { color: var(--dim); }
.sym b { font-family: "Cambria Math", "STIX Two Math", "Times New Roman", serif; font-style: italic; font-weight: 400; color: var(--cyan); font-size: 1.05em; }
.m-sign dd { color: #c9d4ff; }
.m-trap dt { color: var(--red); }
.m-trap dd { color: #ffd0d0; }
.m-note dd { color: var(--dim); }
.tch { margin: 6px 0 0; padding: 5px 9px; border-left: 3px solid var(--gold); background: rgba(255,209,102,.08); border-radius: 0 8px 8px 0; font-size: 13.5px; line-height: 1.55; }
.tch-skip { border-left-color: #6b7398; background: rgba(107,115,152,.12); color: var(--dim); }
.src { margin: 5px 0 0; font-size: 12px; color: #7d89b0; }
.off { display: none !important; }
.foot { margin: 30px 0 40px; color: #6f7ca3; font-size: 12.5px; text-align: center; }
@media (max-width: 899px) {
  .cards { grid-template-columns: minmax(0, 1fr); }
  .sec.teacher .card { display: block; }
}
@media (max-width: 560px) {
  :root { --stick: 86px; }
  body { font-size: 15px; }
  .wrap { padding: 0 12px; }
  .top { gap: 6px; padding: 6px 0; }
  .top h1 { font-size: 17px; }
  .top h1 small, .toc a .w, .btn .lbl { display: none; }
  .btn { padding: 5px 10px; }
  .toc { margin: 0 -12px; padding: 0 12px 7px; }
  .toc a { padding: 1px 10px; }
  .sec.teacher { padding: 10px 10px 12px; margin-left: -4px; margin-right: -4px; }
  .sec-h { font-size: 19px; }
  .sec.teacher .sec-h { font-size: 20px; }
  .card { padding: 9px 10px 8px; }
  .meta { font-size: 13.5px; }
  .meta > div { grid-template-columns: 4.2em minmax(0, 1fr); gap: 6px; }
  .tools .tg { flex: 1 1 auto; }
}
/* 列印：白底黑字、兩欄、全部條目都印 */
@page { size: A4; margin: 11mm 9mm 12mm; }
@media print {
  :root { --bg:#fff; --panel:#fff; --panel2:#f3f3f3; --line:#999; --text:#000; --dim:#333; --gold:#000; --cyan:#000; --red:#000; --violet:#333; }
  body { background: #fff !important; color: #000; font-size: 8.6pt; line-height: 1.38; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .wrap { max-width: none; padding: 0; }
  .stick, .tools, .noprint, #none, #none.off { display: none !important; }
  .card.off, .grp.off, .sec.off, .part.off { display: block !important; }
  .print-h { display: block !important; margin: 0 0 2mm; font-size: 15pt; font-weight: 700; }
  .hero { padding: 0; }
  .hero p, .legend { font-size: 8pt; color: #222; }
  .part { margin: 4mm 0 0; font-size: 9pt; color: #000; border-bottom: 1.2pt solid #000; break-after: avoid; page-break-after: avoid; }
  .part b { font-size: 11pt; }
  .part.p2 { break-before: page; page-break-before: always; }
  .sec { margin: 3mm 0 0; }
  .sec-h, .grp-h, .lead { break-after: avoid; page-break-after: avoid; }
  .sec-h { font-size: 12pt; margin: 0 0 1mm; border-bottom: .6pt solid #000; }
  .sec.teacher { padding: 2mm 3mm; border: 1.4pt solid #000; border-radius: 3mm; background: #fff; }
  .sec.teacher .sec-h { font-size: 13pt; color: #000; }
  .grp { margin: 2mm 0 0; }
  .grp-h { font-size: 9.5pt; color: #000; margin: 0 0 1.2mm; }
  .grp-h::after { background: #999; }
  .cards, .sec.teacher .cards { display: block; column-count: 2; column-gap: 4mm; }
  .card, .sec.teacher .card { display: block; break-inside: avoid; page-break-inside: avoid; margin: 0 0 2mm; padding: 1.6mm 2.2mm; border: .6pt solid #888; border-radius: 1.6mm; background: #fff; opacity: 1; }
  .card.star { border: 1.4pt solid #000; border-left-width: 3pt; }
  .card.skip { border: .6pt dashed #999; color: #555; opacity: .8; }
  .card.skip .formula { background: #f6f6f6; }
  .card-h { margin: 0 0 1mm; }
  .card-t { font-size: 9.6pt; }
  .badge-star, .badge-star.b2, .badge-star.b1 { background: #fff; color: #000; border: .8pt solid #000; font-weight: 700; }
  .badge-skip { background: #fff; color: #555; border: .6pt dashed #777; }
  .kind { border-color: #555; color: #333; }
  .formula, .sec.teacher .formula { font-size: 11pt; padding: 1mm 1.6mm; margin: 0 0 1mm; background: #f2f2f2; overflow: visible; }
  .formula .fl { white-space: normal; width: auto; text-align: center; }
  .k-rule .formula, .sec.teacher .k-rule .formula { font-size: 8.4pt; }
  .k-rule .formula .fl { text-align: left; }
  .meta { font-size: 8pt; gap: .4mm; }
  .meta dt { font-size: 7.4pt; }
  .sym b { color: #000; }
  .m-sign dd, .m-trap dd, .m-note dd { color: #000; }
  .m-trap dd { font-weight: 600; }
  .tch { font-size: 7.6pt; padding: .6mm 1.6mm; background: #fff; border-left: 1.6pt solid #000; }
  .tch-skip { border-left: 1pt dashed #777; color: #444; }
  .src { font-size: 7pt; color: #444; margin-top: .6mm; }
  .skipline { font-size: 8pt; color: #000; background: #fff; border-left: 2pt solid #000; padding: 1mm 2mm; break-inside: avoid; }
  .foot { margin: 4mm 0 0; color: #444; font-size: 7pt; }
  a { color: #000; text-decoration: none; }
}
.print-h { display: none; }
"""

JS = r"""
(function () {
  'use strict';
  var KEY = 'physopt-formula-sheet';
  var st = { star: false, noskip: false };
  try { var s = JSON.parse(localStorage.getItem(KEY) || '{}'); st.star = !!s.star; st.noskip = !!s.noskip; } catch (e) { }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) { } }
  var $ = function (q, r) { return (r || document).querySelector(q); }, $$ = function (q, r) { return Array.prototype.slice.call((r || document).querySelectorAll(q)); };
  var inFrame = window.parent && window.parent !== window;
  function back() { if (inFrame) { try { window.parent.postMessage({ type: 'lab-close' }, '*'); } catch (e) { } } else location.href = '../../index.html'; }
  $('#back').addEventListener('click', back);
  $('#print').addEventListener('click', function () { window.print(); });
  var q = $('#q'), tStar = $('#tStar'), tSkip = $('#tSkip'), cnt = $('#cnt'), none = $('#none');
  var cards = $$('.card'), secs = $$('.sec'), grps = $$('.grp'), total = cards.length;
  var norm = function (s) { return String(s || '').toLowerCase().replace(/\s+/g, ''); };
  cards.forEach(function (c) { c._q = norm(c.getAttribute('data-q')); c._star = +c.getAttribute('data-star'); c._skip = c.getAttribute('data-skip') === '1'; });
  function apply() {
    var words = String(q.value || '').toLowerCase().split(/\s+/).filter(Boolean).map(norm), n = 0;
    cards.forEach(function (c) {
      var show = (!st.star || c._star > 0) && (!st.noskip || !c._skip) && words.every(function (w) { return c._q.indexOf(w) >= 0; });
      c.classList.toggle('off', !show); if (show) n++;
    });
    grps.forEach(function (g) { g.classList.toggle('off', !g.querySelector('.card:not(.off)')); });
    secs.forEach(function (s) {
      var k = s.querySelectorAll('.card:not(.off)').length; s.classList.toggle('off', !k);
      var a = $('.toc a[href="#' + s.id + '"]'); if (a) { a.classList.toggle('empty', !k); var c = a.querySelector('.c'); if (c) c.textContent = k; }
    });
    $$('.part').forEach(function (p) { var sel = p.getAttribute('data-for'); p.classList.toggle('off', !!sel && !$$(sel).some(function (s) { return !s.classList.contains('off'); })); });
    tStar.setAttribute('aria-pressed', st.star ? 'true' : 'false');
    tSkip.setAttribute('aria-pressed', st.noskip ? 'true' : 'false');
    cnt.textContent = '顯示 ' + n + '／' + total + ' 條';
    none.classList.toggle('off', n > 0);
    spy();
  }
  q.addEventListener('input', apply);
  tStar.addEventListener('click', function () { st.star = !st.star; save(); apply(); });
  tSkip.addEventListener('click', function () { st.noskip = !st.noskip; save(); apply(); });
  $('#clear').addEventListener('click', function () { q.value = ''; st.star = false; st.noskip = false; save(); apply(); q.focus(); });
  document.addEventListener('keydown', function (e) {
    var typing = e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA');
    if (e.key === '/' && !typing && !e.ctrlKey && !e.metaKey) { e.preventDefault(); q.focus(); q.select(); return; }
    if (e.key === 'Escape') {
      if (e.target === q && q.value) { q.value = ''; apply(); return; }
      if (inFrame) back();
    }
  });
  // 目錄：點了捲到該節；捲動時高亮目前所在的節
  var stick = $('.stick'), toc = $('#toc'), links = $$('.toc a');
  function setStick() { document.documentElement.style.setProperty('--stick', (stick.offsetHeight + 8) + 'px'); }
  links.forEach(function (a) {
    a.addEventListener('click', function (e) {
      var t = document.getElementById(a.getAttribute('href').slice(1)); if (!t) return;
      e.preventDefault(); t.scrollIntoView({ block: 'start' });
      try { history.replaceState(null, '', a.getAttribute('href')); } catch (er) { }
      mark(a);
    });
  });
  var cur = null;
  function mark(a) {
    if (a === cur) return; cur = a;
    links.forEach(function (x) { x.classList.toggle('on', x === a); if (x === a) x.setAttribute('aria-current', 'true'); else x.removeAttribute('aria-current'); });
    if (a) { var l = a.offsetLeft - 12, r = a.offsetLeft + a.offsetWidth + 12; if (l < toc.scrollLeft) toc.scrollLeft = l; else if (r > toc.scrollLeft + toc.clientWidth) toc.scrollLeft = r - toc.clientWidth; }
  }
  var ticking = false;
  function spy() {
    ticking = false;
    var y = stick.offsetHeight + 24, best = null;
    secs.forEach(function (s) { if (!s.classList.contains('off') && s.getBoundingClientRect().top <= y) best = s; });
    if (!best) best = secs.filter(function (s) { return !s.classList.contains('off'); })[0];
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) { var vis = secs.filter(function (s) { return !s.classList.contains('off'); }); if (vis.length) best = vis[vis.length - 1]; }
    mark(best ? $('.toc a[href="#' + best.id + '"]') : null);
  }
  addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(spy); } }, { passive: true });
  addEventListener('resize', function () { setStick(); spy(); });
  setStick(); apply();
  if (location.hash) { var t0 = document.getElementById(location.hash.slice(1)); if (t0) t0.scrollIntoView({ block: 'start' }); }
  window.FORMULA_SHEET = { apply: apply, state: st };
})();
"""


def build_html(sections):
    total = sum(len(g['items']) for d in sections for g in d['groups'])
    nstar = sum(1 for d in sections for g in d['groups'] for it in g['items'] if it.get('star', 0) > 0)
    teacher = [d for d in sections if d['section'] == 'teacher']
    units = [d for d in sections if d['section'] != 'teacher']
    toc = []
    for d in sections:
        n = sum(len(g['items']) for g in d['groups'])
        if d['section'] == 'teacher':
            toc.append('<a class="t" href="#sec-teacher" aria-label="%s">%s<span class="c">%d</span></a>' % (E(d['_navlabel']), E(d['_nav']), n))
        else:
            toc.append('<a href="#sec-%s" aria-label="%s"><span class="w">單元</span>%s<span class="c">%d</span></a>' % (d['section'], E(d['_navlabel']), E(d['_nav']), n))
    body = []
    if teacher:
        body.append('<h2 class="part p1" data-for=".sec.teacher">第一部分<b>老師說會考的公式</b></h2>')
        body.append(section_html(teacher[0]))
    if units:
        body.append('<h2 class="part p2" data-for=".sec:not(.teacher)">第二部分<b>單元六～十二公式總整理</b></h2>')
        body.extend(section_html(d) for d in units)
    return '''<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="dark">
<title>公式總整理｜生理光學期末</title>
<!-- 本頁由 tools/final-exam-qa/formula_sheet.py 產生，請改 tools/final-exam-qa/formula/*.json 後重跑，不要手改 -->
<style>%(css)s</style>
</head>
<body>
<div class="stick">
  <div class="wrap">
    <header class="top">
      <button class="btn" id="back" type="button" aria-label="回到課程">← <span class="lbl">回到課程</span></button>
      <h1>📐 公式總整理<small>生理光學期末・單元六～十二</small></h1>
      <button class="btn" id="print" type="button" aria-label="列印這一頁">🖨 <span class="lbl">列印</span></button>
    </header>
    <nav class="toc" id="toc" aria-label="章節目錄">%(toc)s</nav>
  </div>
</div>
<main class="wrap">
  <div class="print-h">公式總整理｜生理光學期末（單元六～十二）</div>
  <div class="hero">
    <p>先看老師說會考的，再依單元查。每條：公式 → 符號與單位 → 什麼時候用 → 最容易錯的一件事。距離換公尺、屈光力用 D（只有稜鏡度與離軸距離 h 用公分）。共 %(total)d 條，其中老師點名 %(nstar)d 條。</p>
    <p class="legend"><span>★★★ 老師說會考</span><span>★★ 老師說要記</span><span>★ 稍微記</span><span>🚫 老師說不用背（灰色）</span></p>
  </div>
  <div class="tools" role="search">
    <label class="search"><span aria-hidden="true">🔍</span><span class="sr">搜尋公式</span><input id="q" type="search" placeholder="搜尋名稱、符號、用途（例：頂點、Fs、阿貝）" autocomplete="off" enterkeyhint="search"></label>
    <button class="btn tg" id="tStar" type="button" aria-pressed="false" aria-label="只看老師點名的公式">★ 只看老師點名</button>
    <button class="btn tg" id="tSkip" type="button" aria-pressed="false" aria-label="隱藏老師說不用背的公式">🚫 隱藏不用背</button>
    <span class="count" id="cnt" aria-live="polite"></span>
  </div>
  <div class="none off" id="none" role="status">沒有符合的公式。換個關鍵字，或 <button class="btn" id="clear" type="button" aria-label="清除搜尋與篩選">清除搜尋與篩選</button></div>
  %(body)s
  <p class="foot">內容取自本站第六～十二單元教材與期末考點清單；老師原話附錄音日期與時間。未經老師審閱。</p>
</main>
<script>%(js)s</script>
</body>
</html>
''' % {'css': CSS, 'js': JS, 'toc': ''.join(toc), 'body': '\n'.join(body), 'total': total, 'nstar': nstar}


# ---------------- 核對清單 ----------------
def md_cell(s):
    return (s or '').replace('|', '\\|').replace('\n', '<br>').strip() or '—'


def build_md(sections):
    out = ['# 公式總整理：逐條核對清單', '',
           '> 由 `tools/final-exam-qa/formula_sheet.py` 從 `tools/final-exam-qa/formula/*.json` 產生，請改 JSON 後重跑，不要手改本檔。網頁：`lab/physopt/formula-sheet.html`。', '']
    stats = []
    for d in sections:
        items = [it for g in d['groups'] for it in g['items']]
        stats.append((d, len(items), sum(1 for it in items if it.get('star', 0) > 0), sum(1 for it in items if it.get('skip'))))
    t = [s for s in stats if s[0]['section'] == 'teacher']
    u = [s for s in stats if s[0]['section'] != 'teacher']
    out.append('## 條數統計')
    out.append('')
    if t: out.append('- 老師會考（第一部分）：%d 條' % t[0][1])
    for d, n, ns, nk in u:
        out.append('- %s：%d 條（★ %d、不用背 %d）' % (d['title'], n, ns, nk))
    if u: out.append('- 單元六～十二合計：%d 條（★ %d、不用背 %d）' % (sum(s[1] for s in u), sum(s[2] for s in u), sum(s[3] for s in u)))
    out.append('- 全頁合計：%d 條' % sum(s[1] for s in stats))
    out.append('')
    for d in sections:
        out.append('## %s' % d['title'])
        out.append('')
        if d.get('lead'): out.append(d['lead']); out.append('')
        out.append('| id | 名稱 | 公式 | 符號與單位 | 正負號 | 何時用 | 易錯 | 出處 | ★／不用背 | 老師原話 |')
        out.append('|---|---|---|---|---|---|---|---|---|---|')
        for g in d['groups']:
            for it in g['items']:
                star = it.get('star', 0)
                mark = ('★' * star + (' ' + it['kp'] if it.get('kp') else '')) if star else ('不用背' if it.get('skip') else '—')
                name = '%s%s（%s）' % (it['name'], '〔%s〕' % KINDS[it['kind']] if KINDS[it['kind']] else '', g['name'])
                if it.get('note'): name += '<br>補充：' + it['note']
                out.append('| %s |' % ' | '.join(md_cell(x) for x in [
                    it['id'], name, '<br>'.join(it['plain']), it.get('symbols', ''), it.get('sign', ''), it['use'], it['trap'], it['source'], mark, it.get('teacher', '')]))
        if d.get('skipLine'): out.append(''); out.append('🚫 ' + d['skipLine'])
        out.append('')
    return '\n'.join(out) + '\n', stats


def main():
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    ap =argparse.ArgumentParser()
    ap.add_argument('--src', default=SRC); ap.add_argument('--out', default=OUT); ap.add_argument('--md', default=MD)
    ap.add_argument('--allow-missing', action='store_true'); ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    sections, errs = load_sections(a.src, a.allow_missing)
    if errs:
        print('驗證失敗（%d 項）：' % len(errs)); [print('  -', e) for e in errs]; sys.exit(1)
    if not sections: sys.exit('沒有任何片段')
    page = build_html(sections)
    md, stats = build_md(sections)
    if '???' in page or '\ufffd' in page: sys.exit('產生的網頁有「???」或亂碼')
    if not a.check:
        for p, txt in ((a.out, page), (a.md, md)):
            os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
            with io.open(p, 'w', encoding='utf-8', newline='\n') as f: f.write(txt)
        print('->', os.path.relpath(os.path.abspath(a.out), ROOT)); print('->', os.path.relpath(os.path.abspath(a.md), ROOT))
    tot = [0, 0, 0]
    for d, n, ns, nk in stats:
        print('%-8s %3d 條  ★ %3d  不用背 %3d' % (d['section'], n, ns, nk))
        tot[0] += n; tot[1] += ns; tot[2] += nk
    print('%-8s %3d 條  ★ %3d  不用背 %3d' % ('合計', tot[0], tot[1], tot[2]))


if __name__ == '__main__':
    main()
