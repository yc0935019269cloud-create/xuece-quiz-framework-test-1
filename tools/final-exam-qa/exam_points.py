# -*- coding: utf-8 -*-
"""國考考點總整理：產生 lab/physopt/exam-points.html（單一頁面，CSS／JS 內嵌、不連外、file:// 可開）。

用法：python tools/final-exam-qa/exam_points.py [--check]
- 題目歸類與計數：exam_points_classify.py（本站「國考題（期末考範圍）」＋「老師抓的」，去重後每題一個主考點）。
- 考點說明與例題：exam-points.json。例題的題幹、選項、答案、詳解一律直接讀題庫原文，不改寫。
- 詳解只拿掉「網站答案／本站同題／出處／單元對應依據」這類說明列（出處另外顯示）。
- --check：只驗證（每個考點都有題、例題存在且屬於該考點、答案在選項內），不寫檔。
另輸出 docs/期末考點總整理/國考考點清單.md（每個考點的題目出處，給人與審查模型核對）。
"""
import argparse, html, io, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exam_points_classify as C  # noqa: E402

ROOT = C.ROOT
CFG = C.CFG
OUT = os.path.join(ROOT, 'lab', 'physopt', 'exam-points.html')
MD = os.path.join(ROOT, 'docs', '期末考點總整理', '國考考點清單.md')
HOT, COMMON = 20, 10   # 🔥 高頻：≥20 題；常考：≥10 題
GIST_TAGS = re.compile(r'</?(i|b|sub|sup)>')
DROP = re.compile(r'^\*\*(網站答案|本站同題|出處|單元對應依據)\*\*|^以下為本站同題的詳解')


def esc(s):
    return html.escape(s, quote=True)


def inline(s):
    s = esc(s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    return s


def md(text):
    """題庫用到的 markdown 子集：段落、- 清單、| 表格 |、``` 程式碼區塊、**粗體**。"""
    lines = text.split('\n'); out = []; i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.strip().startswith('```'):
            buf = []; i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                buf.append(lines[i]); i += 1
            i += 1
            out.append('<pre>' + esc('\n'.join(buf)) + '</pre>'); continue
        if ln.strip().startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-{2,}:?', c) for c in cells): rows.append(cells)
                i += 1
            t = ''.join('<tr>' + ''.join(('<th>%s</th>' if r == 0 else '<td>%s</td>') % inline(c) for c in row) + '</tr>'
                        for r, row in enumerate(rows))
            out.append('<table>' + t + '</table>'); continue
        if re.match(r'\s*[-*] ', ln):
            items = []
            while i < len(lines) and re.match(r'\s*[-*] ', lines[i]):
                items.append('<li>' + inline(re.sub(r'^\s*[-*] ', '', lines[i])) + '</li>'); i += 1
            out.append('<ul>' + ''.join(items) + '</ul>'); continue
        if ln.strip(): out.append('<p>' + inline(ln) + '</p>')
        i += 1
    return '\n'.join(out)


def head_label(it):
    """題目出處短標籤（由題幹第一行的【…】取得）。"""
    h = C.text(it['q']['stem']).split('\n')[0]
    m = re.match(r'【(\d+) (師高|師特|生普|生特) 第 (\d+) 題】', h)
    if m:
        lab = '%s %s %s' % m.groups()
        if 'optq' in it['set']: lab += '（視光學卷）'
        return lab
    m = re.match(r'【老師抓的｜(\d+)年(.+?) 第 (\d+) 題】', h)
    if m:
        kind = {'高考': '師高', '特考': '師特', '第一次特考': '師特（一）', '第二次特考': '師特（二）',
                '高考（花東補考）': '師高（花東補考）'}.get(m.group(2))
        if not kind: raise SystemExit('看不懂考試別：' + it['qid'] + ' ' + h)
        return '%s %s %s' % (m.group(1), kind, m.group(3))
    raise SystemExit('看不懂題號：' + it['qid'] + ' ' + h)


def stem_body(it):
    s = C.text(it['q']['stem'])
    return re.sub(r'^【[^】]*】\s*', '', s).strip()


def explain_parts(it):
    lines = C.text(it['q'].get('explain')).split('\n')
    src = [re.sub(r'^\*\*出處\*\*：', '', l).strip() for l in lines if l.startswith('**出處**')]
    body = [l for l in lines if not DROP.search(l.strip())]
    while body and not body[0].strip(): body.pop(0)
    return '\n'.join(body).strip(), (src[-1] if src else '')


def collect():
    items = C.load(); topic = C.classify(items)
    by = {i['qid']: i for i in items}
    # 本站題有沒有出現在「老師抓的」：老師抓的題目詳解寫「本站同題：<題本名> 第 n 題」
    ownkey = {(i['setname'], str(i['q']['n'])): i['qid'] for i in items if not i['ts']}
    picked = set()
    for i in items:
        if not i['ts']: continue
        if not i['dup']: picked.add(i['qid']); continue
        m = re.search(r'本站同題\*\*：(【國考・[^】]+】\d+ 年 驗光師／驗光生) 第 (\d+) 題', C.text(i['q'].get('explain')))
        m2 = re.search(r'（(physopt-s115[bc]-[\w-]+)，第 (\d+) 題', C.text(i['q'].get('explain')))
        if m and (m.group(1), m.group(2)) in ownkey: picked.add(ownkey[(m.group(1), m.group(2))])
        elif m2 and m2.group(1) + '-' + m2.group(2) in by: picked.add(m2.group(1) + '-' + m2.group(2))
        else: raise SystemExit('老師抓的同題對不到本站題：' + i['qid'])
    return items, topic, by, picked


MISC = os.path.join(ROOT, 'tools', 'final-exam-qa', 'exam-points-misc.txt')
UNIT_TAG = {'u6': '單元六', 'c': '單元六＋十一', 'u7': '單元七', 'u8': '單元八', 'u9': '單元九', 'u10': '單元十', 'u11': '單元十一', 'u12': '單元十二'}


def load_misc():
    """零碎考點速記：每行「題目id ｜ 題目關鍵字 → 答案要點」（# 開頭為註解）。"""
    out = []
    if not os.path.exists(MISC): return out
    for ln in io.open(MISC, encoding='utf-8'):
        ln = ln.strip()
        if not ln or ln.startswith('#'): continue
        m = re.match(r'(\S+)\s*｜\s*(.+?)\s*→\s*(.+)$', ln)
        if not m: raise SystemExit('零碎速記格式錯誤：' + ln)
        out.append(dict(qid=m.group(1), kw=m.group(2), ans=m.group(3)))
    return out


def qdata(it):
    q = it['q']; body, src = explain_parts(it)
    return {'l': head_label(it), 't': bool(it['ts']), 's': md(stem_body(it)), 'c': [md(c) for c in q['choices']],
            'a': q['answer'], 'e': md(body), 'f': src or head_label(it), 'id': it['qid'], 'p': it['file']}


def build(check_only=False):
    cfg = json.load(io.open(CFG, encoding='utf-8'))
    items, topic, by, picked = collect()
    misc = load_misc()
    errs = []
    groups = {g['id']: g for g in cfg['groups']}
    tops = cfg['topics']; tid = {t['id'] for t in tops}
    per = {}
    for q, t in topic.items(): per.setdefault(t, []).append(q)
    for t in per:
        if t not in tid and t != 'other': errs.append('歸類出現未定義的考點：' + t)
    for t in tops:
        if t['group'] not in groups: errs.append(t['id'] + ' 的 group 不存在')
        if not per.get(t['id']): errs.append(t['id'] + ' 沒有任何題目')
        if not t.get('rule'): errs.append(t['id'] + ' 沒有口訣')
        ex = t.get('example')
        if ex:
            if ex not in by: errs.append(t['id'] + ' 例題不存在：' + ex)
            elif topic.get(ex) != t['id']: errs.append('%s 例題 %s 被歸到 %s' % (t['id'], ex, topic.get(ex)))
            else:
                q = by[ex]['q']
                if q['type'] != 'single' or q['answer'] not in 'ABCD'[:len(q['choices'])]: errs.append(ex + ' 答案不在選項內')
    seen = set()
    for m in misc:
        if m['qid'] not in topic: errs.append('零碎速記題目不在範圍內：' + m['qid'])
        if m['qid'] in seen: errs.append('零碎速記重複：' + m['qid'])
        seen.add(m['qid'])
    unique = len(topic); total = len(items); dup = sum(1 for i in items if i['dup'])
    n_own = sum(1 for i in items if not i['ts']); n_ts = total - n_own
    years = sorted({int(i['year']) for i in items if i.get('year')})
    if errs:
        raise SystemExit('\n'.join(errs))
    if check_only:
        print('OK：%d 題（去重後 %d），%d 個考點，零碎速記 %d 行' % (total, unique, len(tops), len(misc))); return

    def year_of(q): return int(by[q]['year'])
    def sort_q(qs): return sorted(qs, key=lambda q: (-year_of(q), head_label(by[q])))
    rank = sorted(tops, key=lambda t: (-len(per[t['id']]), cfg['topics'].index(t)))
    order = {t['id']: k + 1 for k, t in enumerate(rank)}

    def qbtn(q, cls='qb'):
        return '<button type="button" class="%s" data-q="%s">%s%s</button>' % (
            cls, esc(q), esc(head_label(by[q])), '<span class="pk" title="老師抓的">★</span>' if q in picked else '')

    # ---- 考點卡（依出現次數排序） ----
    bands = [('hot', '🔥 高頻考點（%d 次以上）' % HOT, lambda n: n >= HOT),
             ('common', '常考考點（%d～%d 次）' % (COMMON, HOT - 1), lambda n: COMMON <= n < HOT),
             ('rest', '其他考點（%d 次以下）' % (COMMON - 1), lambda n: n < COMMON)]
    secs = []; toc = []
    for bid, btitle, f in bands:
        bt = [t for t in rank if f(len(per[t['id']]))]
        if not bt: continue
        toc.append('<a href="#b-%s"%s>%s<span class="c">%d</span></a>' % (bid, ' class="t"' if bid == 'hot' else '', esc(btitle.split('（')[0]), len(bt)))
        cards = []
        for t in bt:
            qs = sort_q(per[t['id']]); n = len(qs); npk = sum(1 for q in qs if q in picked)
            lvl = 'hot' if n >= HOT else ('common' if n >= COMMON else '')
            badge = {'hot': '<span class="badge hot">🔥 高頻</span>', 'common': '<span class="badge common">常考</span>'}.get(lvl, '')
            ex = t.get('example')
            if ex:
                it = by[ex]; q = it['q']; body, src = explain_parts(it)
                ch = ''.join('<li%s><span class="opt">%s</span><div class="ct">%s</div></li>' % (
                    ' data-ans="1"' if 'ABCD'[k] == q['answer'] else '', 'ABCD'[k], md(c)) for k, c in enumerate(q['choices']))
                exh = ('<div class="ex"><div class="ex-h"><span class="tag">代表例題</span><span class="src">%s</span></div>'
                       '<div class="stem">%s</div><ol class="choices">%s</ol>'
                       '<details class="ans"><summary>看答案與詳解</summary><div class="ans-b">'
                       '<p class="ans-k">答案：<b>%s</b></p><div class="expl">%s</div>'
                       '<p class="from">出處：%s<br><span class="qid">題庫 %s</span></p></div></details></div>') % (
                    esc(head_label(it)) + ('・老師抓的' if ex in picked else ''), md(stem_body(it)), ch,
                    q['answer'], md(body), esc(src or head_label(it)), esc(ex))
            else:
                exh = '<p class="noex">無國考例題</p>'
            others = [q for q in qs if q != ex]
            cards.append(('<article class="tp %s" id="t-%s" data-n="%d">'
                          '<div class="tp-h"><span class="rk">#%d</span><h3>%s</h3></div>'
                          '<div class="tp-m"><span class="ut">%s</span>%s<span class="cnt">u6–u12 國考出現 <b>%d</b> 次</span>'
                          '<span class="pkn">老師抓的 %d</span></div>'
                          '<div class="rule"><span class="rule-k">🔑 判斷口訣</span>%s</div>%s'
                          '<div class="others"><p class="others-h">其他同考點題目（%d 題，點題號看題目；★＝老師抓的）</p>'
                          '<div class="qbs">%s</div></div></article>') % (
                lvl, t['id'], n, order[t['id']], esc(t['title']), UNIT_TAG[t['group']], badge, n, npk,
                esc(t['rule']), exh, len(others), ''.join(qbtn(q) for q in others)))
        secs.append('<section class="sec" id="b-%s"><h2>%s<small>%d 個考點</small></h2>%s</section>' % (bid, esc(btitle), len(bt), ''.join(cards)))

    # ---- 零碎考點速記表（依單元） ----
    mrows = {}
    for m in misc:
        g = by_group = groups.get(next((t['group'] for t in tops if t['id'] == topic[m['qid']]), 'u8'))
        mrows.setdefault(g['id'], []).append(m)
    mh = []
    for g in cfg['groups']:
        rows = mrows.get(g['id'])
        if not rows: continue
        rows = sorted(rows, key=lambda m: (-year_of(m['qid']), head_label(by[m['qid']])))
        mh.append('<h3 class="mu">%s<small>%d 題</small></h3><ul class="misc">%s</ul>' % (esc(g['title']), len(rows), ''.join(
            '<li><span class="mk">%s</span><span class="ma">→ %s</span><span class="ms">（%s）</span>%s</li>' % (
                esc(m['kw']), esc(m['ans']), esc(head_label(by[m['qid']])), qbtn(m['qid'], 'qb see').replace('">', '">看題目 ', 1).split('看題目 ')[0] + '">看題目</button>')
            for m in rows)))
    if mh:
        toc.append('<a href="#b-misc">零碎速記<span class="c">%d</span></a>' % len(misc))
        secs.append('<section class="sec" id="b-misc"><h2>🧩 零碎考點速記表<small>%d 題</small></h2>'
                    '<p class="lead">口訣套不到的單獨細節題，一題一行：題目關鍵字 → 答案（年份、題號）。按「看題目」看完整題目與詳解。</p>%s</section>' % (len(misc), ''.join(mh)))
    other = per.get('other', [])
    if other and not all(q in seen for q in other):
        secs.append('<p class="other">另有 %d 題不屬於上面任何考點：%s</p>' % (len(other), ''.join(qbtn(q) for q in other)))

    used = set(topic)
    data = {q: qdata(by[q]) for q in sorted(used)}
    js = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    page = TEMPLATE.replace('%%TOC%%', ''.join(toc)).replace('%%SECS%%', '\n'.join(secs)).replace('%%DATA%%', js)
    page = page.replace('%%TOTAL%%', str(total)).replace('%%UNIQUE%%', str(unique)).replace('%%DUP%%', str(dup))
    page = page.replace('%%OWN%%', str(n_own)).replace('%%TS%%', str(n_ts)).replace('%%NT%%', str(len(tops)))
    page = page.replace('%%Y0%%', str(years[0])).replace('%%Y1%%', str(years[-1])).replace('%%NM%%', str(len(misc)))
    page = page.replace("%%HOTN%%", str(HOT)).replace("%%COMN%%", str(COMMON)).replace("%%HOT1%%", str(HOT - 1))
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(page)

    # ---- 核對清單 ----
    L = ['# 國考考點清單（生理光學期末・單元六～十二）', '',
         '由 tools/final-exam-qa/exam_points.py 產生。範圍：本站「國考題（期末考範圍）」%d 題＋「老師抓的」%d 題；'
         '老師抓的題目若與本站期末國考題同題（詳解寫「本站同題」）不重複計，共去掉 %d 題，剩 %d 題。每題只歸一個主考點。' % (n_own, n_ts, dup, unique), '']
    for t in rank:
        qs = sort_q(per[t['id']])
        L.append('## #%d %s（%d 題，老師抓的 %d）' % (order[t['id']], t['title'], len(qs), sum(1 for q in qs if q in picked)))
        L.append('- 口訣：' + t['rule'])
        L.append('- 例題：%s' % (t.get('example') or '無'))
        L.append('- 題目：' + '；'.join('%s〔%s〕' % (head_label(by[q]), q) for q in qs)); L.append('')
    if other: L += ['## 未歸類', '- ' + '；'.join('%s〔%s〕' % (head_label(by[q]), q) for q in other), '']
    if misc:
        L += ['## 零碎考點速記（%d 題）' % len(misc)] + ['- %s → %s（%s〔%s〕）' % (m['kw'], m['ans'], head_label(by[m['qid']]), m['qid']) for m in misc] + ['']
    os.makedirs(os.path.dirname(MD), exist_ok=True)
    io.open(MD, 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
    print('寫入', os.path.relpath(OUT, ROOT), '與', os.path.relpath(MD, ROOT), '：%d 題，去重後 %d，%d 個考點，零碎 %d' % (total, unique, len(tops), len(misc)))


TEMPLATE = r'''<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="dark">
<title>國考考點總整理｜生理光學期末</title>
<!-- 本頁由 tools/final-exam-qa/exam_points.py 產生，請改 exam-points.json／exam-points-misc.txt 或題庫後重跑，不要手改 -->
<style>
:root { --bg:#0b1020; --panel:#141b33; --panel2:#1b2444; --line:#2b3763; --text:#eef2ff; --dim:#9aa7cc; --gold:#ffd166; --cyan:#6ee7ff; --red:#ff7b7b; --green:#7bed9f; --violet:#b9a2ff; --stick: 96px; }
* { box-sizing: border-box; }
html { scroll-padding-top: var(--stick); }
html.mdl-open, html.mdl-open body { overflow: hidden; }
body { margin: 0; background: var(--bg); color: var(--text); font: 15.5px/1.65 "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", system-ui, sans-serif; -webkit-text-size-adjust: 100%; overflow-x: hidden; overflow-wrap: anywhere; }
button { font: inherit; color: inherit; }
.wrap { max-width: 920px; margin: 0 auto; padding: 0 14px; }
.stick { position: sticky; top: 0; z-index: 20; background: rgba(11,16,32,.96); border-bottom: 1px solid var(--line); backdrop-filter: blur(6px); }
.top { display: flex; align-items: center; gap: 10px; padding: 8px 0; }
.top h1 { flex: 1; min-width: 0; margin: 0; font-size: 19px; letter-spacing: .04em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.top h1 small { margin-left: 8px; font-size: 13px; font-weight: 400; color: var(--dim); letter-spacing: 0; }
.btn { flex: none; border: 1px solid var(--line); background: var(--panel2); color: var(--text); border-radius: 10px; padding: 6px 12px; cursor: pointer; white-space: nowrap; line-height: 1.4; }
.btn:hover, .btn:focus-visible { border-color: var(--cyan); }
.btn[aria-pressed="true"] { background: var(--gold); border-color: var(--gold); color: #1b1300; font-weight: 700; }
:focus-visible { outline: 2px solid var(--cyan); outline-offset: 2px; }
.toc { display: flex; gap: 6px; padding: 0 0 8px; overflow-x: auto; scrollbar-width: none; overscroll-behavior-x: contain; }
.toc::-webkit-scrollbar { display: none; }
.toc a { flex: none; display: inline-flex; align-items: baseline; gap: 5px; color: var(--dim); text-decoration: none; border: 1px solid var(--line); border-radius: 999px; padding: 2px 12px; font-size: 14px; }
.toc a .c { font-size: 11.5px; opacity: .75; }
.toc a:hover { color: var(--text); border-color: var(--cyan); }
.toc a.t { color: var(--gold); border-color: rgba(255,209,102,.55); }
.hero { padding: 14px 0 4px; }
.hero p { margin: 0 0 6px; color: var(--dim); font-size: 14px; }
.hero b { color: var(--text); }
.tools { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 2px; }
.sec { margin: 24px 0 0; }
.sec h2 { margin: 0 0 10px; padding: 0 0 6px; font-size: 19px; border-bottom: 1px solid var(--line); }
.sec h2 small, .mu small { margin-left: 8px; font-size: 13px; font-weight: 400; color: var(--dim); }
.lead { margin: 0 0 8px; color: var(--dim); font-size: 14px; }
.tp { margin: 0 0 14px; padding: 12px 13px; background: var(--panel); border: 1px solid var(--line); border-radius: 14px; }
.tp.hot { border-left: 5px solid var(--red); }
.tp.common { border-left: 5px solid var(--gold); }
.tp-h { display: flex; align-items: baseline; gap: 8px; }
.tp-h h3 { margin: 0; font-size: 17.5px; line-height: 1.4; flex: 1; min-width: 0; }
.rk { flex: none; font-size: 13px; color: var(--dim); font-variant-numeric: tabular-nums; }
.tp-m { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; margin: 4px 0 8px; }
.ut { font-size: 12px; padding: 0 7px; border-radius: 6px; border: 1px solid var(--violet); color: var(--violet); line-height: 1.6; }
.badge { flex: none; font-size: 12px; padding: 0 8px; border-radius: 999px; line-height: 1.7; white-space: nowrap; }
.badge.hot { background: var(--red); color: #200; font-weight: 700; }
.badge.common { background: rgba(255,209,102,.85); color: #1b1300; font-weight: 700; }
.cnt { font-size: 13px; color: var(--dim); }
.cnt b { font-size: 19px; color: var(--gold); font-variant-numeric: tabular-nums; }
.pkn { font-size: 12px; color: var(--dim); }
.rule { margin: 0 0 10px; padding: 9px 11px; border: 1px solid rgba(255,209,102,.55); background: rgba(255,209,102,.08); border-radius: 10px; font-size: 15.5px; }
.rule-k { display: block; font-size: 12.5px; font-weight: 700; color: var(--gold); margin-bottom: 2px; }
.ex { border: 1px solid var(--line); border-radius: 12px; padding: 10px 11px; background: rgba(27,36,68,.45); }
.ex-h { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; margin: 0 0 6px; }
.tag { font-size: 12px; padding: 0 7px; border-radius: 6px; border: 1px solid var(--cyan); color: var(--cyan); line-height: 1.6; }
.src { font-size: 13px; color: var(--gold); font-weight: 700; }
.stem p, .expl p, .ct p { margin: 0 0 4px; }
.stem ul, .expl ul { margin: 2px 0 6px; padding-left: 1.3em; }
.choices { list-style: none; margin: 6px 0 8px; padding: 0; display: grid; gap: 4px; }
.choices li { display: flex; gap: 8px; align-items: flex-start; padding: 5px 8px; border: 1px solid var(--line); border-radius: 9px; background: var(--panel); }
.choices .opt { flex: none; width: 1.7em; height: 1.7em; display: inline-flex; align-items: center; justify-content: center; border-radius: 50%; background: var(--panel2); font-weight: 700; font-size: 13.5px; }
.choices .ct { min-width: 0; flex: 1; }
.ex.show li[data-ans], .mdl li[data-ans] { border-color: var(--green); }
.ex.show li[data-ans] .opt, .mdl li[data-ans] .opt { background: var(--green); color: #032; }
details > summary { cursor: pointer; color: var(--cyan); font-size: 14px; list-style: none; padding: 4px 0; }
details > summary::-webkit-details-marker { display: none; }
details > summary::before { content: "▸ "; }
details[open] > summary::before { content: "▾ "; }
.ans > summary { display: inline-block; border: 1px solid var(--cyan); border-radius: 9px; padding: 4px 12px; }
.ans-b { margin-top: 8px; padding: 9px 11px; border-left: 4px solid var(--green); background: rgba(123,237,159,.07); border-radius: 0 10px 10px 0; }
.ans-k { margin: 0 0 6px; }
.ans-k b { color: var(--green); font-size: 18px; }
.expl { font-size: 14.5px; }
.expl b, .stem b { color: var(--gold); }
.from { margin: 8px 0 0; font-size: 12.5px; color: var(--dim); }
.qid { font-size: 11.5px; opacity: .75; }
pre { margin: 4px 0 6px; padding: 7px 9px; background: var(--panel2); border-radius: 8px; font: 14px/1.55 "Cambria Math", "Consolas", "Noto Sans TC", monospace; white-space: pre-wrap; overflow-wrap: anywhere; }
code { font-family: "Consolas", monospace; background: var(--panel2); padding: 0 4px; border-radius: 4px; }
table { width: 100%; border-collapse: collapse; margin: 4px 0 8px; font-size: 13.5px; }
th, td { border: 1px solid var(--line); padding: 3px 6px; text-align: left; vertical-align: top; overflow-wrap: anywhere; }
th { background: var(--panel2); }
.others { margin: 10px 0 0; }
.others-h { margin: 0 0 4px; font-size: 13px; color: var(--dim); }
.qbs { display: flex; flex-wrap: wrap; gap: 5px; }
.qb { border: 1px solid var(--line); background: var(--panel2); border-radius: 8px; padding: 1px 8px; font-size: 13px; cursor: pointer; color: var(--text); line-height: 1.6; }
.qb:hover, .qb:focus-visible { border-color: var(--cyan); }
.pk { color: var(--gold); margin-left: 2px; }
.mu { margin: 16px 0 6px; font-size: 16px; color: var(--cyan); }
.misc { list-style: none; margin: 0; padding: 0; display: grid; gap: 4px; }
.misc li { padding: 6px 9px; background: var(--panel); border: 1px solid var(--line); border-radius: 9px; font-size: 14.5px; }
.misc .mk { font-weight: 700; }
.misc .ma { margin-left: 4px; color: var(--green); }
.misc .ms { margin-left: 4px; font-size: 12.5px; color: var(--dim); }
.misc .qb { margin-left: 6px; color: var(--cyan); border-color: rgba(110,231,255,.5); }
.noex, .other { color: var(--dim); font-size: 14px; }
.foot { margin: 28px 0 40px; color: var(--dim); font-size: 13px; }
/* 懸浮視窗 */
.mdl { position: fixed; inset: 0; z-index: 60; display: flex; align-items: center; justify-content: center; padding: 12px; }
.mdl[hidden] { display: none; }
.mdl-bg { position: absolute; inset: 0; background: rgba(3,6,15,.72); }
.mdl-box { position: relative; width: min(720px, 100%); max-height: calc(100vh - 24px); max-height: calc(100dvh - 24px); display: flex; flex-direction: column; background: var(--bg); border: 1px solid var(--cyan); border-radius: 14px; box-shadow: 0 10px 40px rgba(0,0,0,.6); }
.mdl-h { flex: none; display: flex; align-items: center; gap: 8px; padding: 9px 10px 9px 14px; border-bottom: 1px solid var(--line); }
.mdl-h b { flex: 1; min-width: 0; color: var(--gold); font-size: 15px; }
.mdl-x { flex: none; border: 1px solid var(--red); background: rgba(255,123,123,.15); color: var(--text); border-radius: 10px; padding: 6px 14px; font-size: 15px; font-weight: 700; cursor: pointer; min-height: 40px; }
.mdl-b { flex: 1; min-height: 0; overflow-y: auto; overscroll-behavior: contain; -webkit-overflow-scrolling: touch; padding: 12px 14px 16px; }
@media (max-width: 560px) {
  body { font-size: 15px; }
  .top h1 { font-size: 17px; }
  .top h1 small, .btn .lbl { display: none; }
  .tp { padding: 10px 10px; }
  .ex { padding: 9px 8px; }
  .mdl { padding: 8px; align-items: flex-end; }
  .mdl-box { max-height: calc(100vh - 16px); max-height: calc(100dvh - 16px); }
}
</style>
</head>
<body>
<div class="stick">
  <div class="wrap">
    <header class="top">
      <button class="btn" id="back" type="button" aria-label="回到課程">← <span class="lbl">回到課程</span></button>
      <h1>🎯 國考考點總整理<small>生理光學期末・單元六～十二</small></h1>
    </header>
    <nav class="toc" id="toc" aria-label="目錄">%%TOC%%</nav>
  </div>
</div>
<main class="wrap">
  <div class="hero">
    <p><b>用法：先背每個考點的「🔑 判斷口訣」</b>——看到題目裡的關鍵字，就知道選什麼、怎麼算；同一個口訣能判斷這個考點的大部分題目。考點依國考出現次數由多到少排。</p>
    <p>統計範圍：本站生理光學「國考題（期末考範圍）」<b>%%OWN%%</b> 題＋「老師抓的（國考複習網站）」<b>%%TS%%</b> 題（%%Y0%%～%%Y1%% 年）。老師抓的題若和本站同題就不重複算（%%DUP%% 題），實際 <b>%%UNIQUE%%</b> 題，歸成 <b>%%NT%%</b> 個考點，每題只算在一個考點。口訣套不到的單獨細節題（%%NM%% 題）放在最下面「零碎考點速記表」。</p>
    <p>🔥 高頻＝%%HOTN%% 次以上、常考＝%%COMN%%～%%HOT1%% 次。代表例題的答案與詳解要點一下才展開；題號按鈕會開懸浮視窗看完整題目。題目一律照題庫原文。</p>
    <div class="tools">
      <button class="btn" id="tAll" type="button">全部例題答案展開</button>
    </div>
  </div>
  %%SECS%%
  <p class="foot">資料來源：題庫 content/bank/physopt（國考題的題幹、選項、答案照考選部試題；老師抓的照老師的國考複習網站）。詳解為本站自編。次數是過去國考的出題次數，不代表期末考一定會考。</p>
</main>
<div class="mdl" id="mdl" hidden>
  <div class="mdl-bg" id="mdlBg"></div>
  <div class="mdl-box" role="dialog" aria-modal="true" aria-labelledby="mdlT">
    <div class="mdl-h"><b id="mdlT"></b><button class="mdl-x" id="mdlX" type="button" aria-label="關閉">✕ 關閉</button></div>
    <div class="mdl-b" id="mdlB"></div>
  </div>
</div>
<script type="application/json" id="qdata">%%DATA%%</script>
<script>
(function () {
  'use strict';
  var $ = function (q, r) { return (r || document).querySelector(q); }, $$ = function (q, r) { return Array.prototype.slice.call((r || document).querySelectorAll(q)); };
  var Q = JSON.parse($('#qdata').textContent);
  var inFrame = window.parent && window.parent !== window;
  function back() { if (inFrame) { try { window.parent.postMessage({ type: 'lab-close' }, '*'); } catch (e) { } } else location.href = '../../index.html'; }
  $('#back').addEventListener('click', back);
  function setStick() { document.documentElement.style.setProperty('--stick', ($('.stick').offsetHeight + 8) + 'px'); }
  addEventListener('resize', setStick); setStick();
  $$('details.ans').forEach(function (d) { d.addEventListener('toggle', function () { d.closest('.ex').classList.toggle('show', d.open); }); });
  var allOpen = false, tAll = $('#tAll');
  tAll.addEventListener('click', function () {
    allOpen = !allOpen; tAll.textContent = allOpen ? '全部例題答案收起' : '全部例題答案展開';
    $$('details.ans').forEach(function (d) { d.open = allOpen; });
  });
  // 懸浮視窗
  var mdl = $('#mdl'), mB = $('#mdlB'), mT = $('#mdlT'), last = null;
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function open(id, btn) {
    var q = Q[id]; if (!q) return;
    last = btn || null;
    mT.textContent = q.l + (q.t ? '・老師抓的' : '');
    mB.innerHTML = '<div class="stem">' + q.s + '</div><ol class="choices">' + q.c.map(function (c, k) {
      var L = 'ABCD'.charAt(k); return '<li' + (L === q.a ? ' data-ans="1"' : '') + '><span class="opt">' + L + '</span><div class="ct">' + c + '</div></li>';
    }).join('') + '</ol><div class="ans-b"><p class="ans-k">答案：<b>' + esc(q.a) + '</b></p><div class="expl">' + q.e + '</div>' +
      '<p class="from">出處：' + esc(q.f) + '<br><span class="qid">題庫 ' + esc(q.id) + '（' + esc(q.p) + '）</span></p></div>';
    mdl.hidden = false; document.documentElement.classList.add('mdl-open'); mB.scrollTop = 0; $('#mdlX').focus();
  }
  function close() {
    if (mdl.hidden) return false;
    mdl.hidden = true; document.documentElement.classList.remove('mdl-open');
    if (last) { try { last.focus({ preventScroll: true }); } catch (e) { } }
    return true;
  }
  document.addEventListener('click', function (e) { var b = e.target.closest && e.target.closest('.qb'); if (b) open(b.getAttribute('data-q'), b); });
  $('#mdlX').addEventListener('click', close);
  $('#mdlBg').addEventListener('click', close);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { if (!close() && inFrame) back(); } });
  window.EXAM_POINTS = { topics: $$('.tp').length, open: open, close: close, data: Q };
})();
</script>
</body>
</html>
'''

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(); ap.add_argument('--check', action='store_true')
    build(ap.parse_args().check)
