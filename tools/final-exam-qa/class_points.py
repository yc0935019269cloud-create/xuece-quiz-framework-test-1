# -*- coding: utf-8 -*-
"""老師課堂題考點總整理：產生 lab/physopt/class-points.html（單一頁面，CSS／JS 內嵌、不連外、file:// 可開）。

用法：python tools/final-exam-qa/class_points.py [--check]
- 範圍：content/bank/physopt 下 path 第二層是「老師課堂題（講義原題）」的題本（含各單元簡報例題、幾何光學部分）。
- 考點、口訣、例題、每題歸屬：class-points.json；零碎速記：class-points-misc.txt。
- 每一題課堂題必須剛好出現在一個考點或速記表（--check 會驗證，漏題或重複就失敗）。
- 題幹、選項、答案、詳解一律直接讀題庫原文；出處用題幹開頭【老師課堂題｜…】的標示。
- 版型沿用 exam_points.py（國考考點總整理）的模板，只換標題、說明與懸浮視窗的答案呈現；exam_points.py 本身不動。
另輸出 docs/期末考點總整理/老師課堂題考點清單.md（每個考點的題目，給人核對）。
"""
import argparse, glob, html, io, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exam_points as E  # noqa: E402

ROOT = E.ROOT
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, 'class-points.json')
MISC = os.path.join(HERE, 'class-points-misc.txt')
OUT = os.path.join(ROOT, 'lab', 'physopt', 'class-points.html')
MD = os.path.join(ROOT, 'docs', '期末考點總整理', '老師課堂題考點清單.md')
SCOPE = '老師課堂題（講義原題）'
HOT, COMMON = 10, 5
esc, md = E.esc, E.md


def text(x):
    return x if isinstance(x, str) else '\n'.join(map(str, x or []))


def load():
    items = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'content', 'bank', 'physopt', '**', '*.json'), recursive=True)):
        d = json.load(io.open(f, encoding='utf-8')); s = d['set']
        if len(s['path']) < 2 or s['path'][1] != SCOPE: continue
        for q in d['questions']:
            qid = s['id'] + '-' + str(q['n'])
            items[qid] = dict(qid=qid, set=s['id'], file=os.path.relpath(f, ROOT).replace('\\', '/'), q=q)
    return items


def full_label(it):
    h = text(it['q']['stem']).split('\n')[0]
    m = re.match(r'【老師課堂題｜(.+)】\s*$', h)
    if not m: raise SystemExit('看不懂出處標示：' + it['qid'] + ' ' + h)
    return m.group(1)


def short_label(it):
    return re.sub(r'（簡報標示相關國考：[^）]*）', '', full_label(it)).strip()


def stem_body(it):
    return re.sub(r'^【[^】]*】\s*', '', text(it['q']['stem'])).strip()


def imgs(q):
    v = q.get('imgs') or q.get('img') or []
    return [v] if isinstance(v, str) else list(v)


def img_html(q):
    return ''.join('<img class="qimg" src="../../%s" alt="題目附圖" loading="lazy">' % esc(p) for p in imgs(q))


def ans_text(q):
    """單選：答案字母；填答：答案；問答：None（另顯示參考答案）。"""
    if q['type'] == 'open': return None
    return str(q['answer'])


def ref_html(q):
    return md(text(q['answer'])) if q['type'] == 'open' else ''


def sec_of_set(set_id):
    m = re.search(r'teacher-u(\d+)', set_id)
    n = int(m.group(1))
    return 'geo' if n <= 5 else 'u%d' % n


def load_misc():
    out = []
    for ln in io.open(MISC, encoding='utf-8'):
        ln = ln.strip()
        if not ln or ln.startswith('#'): continue
        m = re.match(r'(\S+)\s*｜\s*(.+?)\s*→\s*(.+)$', ln)
        if not m: raise SystemExit('零碎速記格式錯誤：' + ln)
        out.append(dict(qid=m.group(1), kw=m.group(2), ans=m.group(3)))
    return out


def qdata(it):
    q = it['q']
    return {'l': short_label(it), 'f': full_label(it), 'k': q['type'], 's': md(stem_body(it)), 'im': imgs(q),
            'c': [md(c) for c in q.get('choices') or []], 'a': ans_text(q), 'r': ref_html(q),
            'e': md(text(q.get('explain'))), 'id': it['qid'], 'p': it['file']}


def validate(cfg, items, misc):
    errs = []; where = {}
    secs = {s['id'] for s in cfg['sections']}
    for t in cfg['topics']:
        if t['section'] not in secs: errs.append(t['id'] + ' 的 section 不存在')
        if not t.get('rule'): errs.append(t['id'] + ' 沒有口訣')
        if t.get('example') not in t['qids']: errs.append(t['id'] + ' 的例題不在該考點題目裡')
        for q in t['qids']:
            if q not in items: errs.append('%s 的題目不存在或不是老師課堂題：%s' % (t['id'], q))
            if q in where: errs.append('%s 重複出現（%s、%s）' % (q, where[q], t['id']))
            where[q] = t['id']
    for m in misc:
        if m['qid'] not in items: errs.append('零碎速記題目不存在或不是老師課堂題：' + m['qid'])
        if m['qid'] in where: errs.append('%s 重複出現（%s、零碎速記）' % (m['qid'], where[m['qid']]))
        where[m['qid']] = 'misc'
    miss = sorted(set(items) - set(where))
    if miss: errs.append('有 %d 題沒有出現在任何考點或速記表：%s' % (len(miss), '、'.join(miss)))
    for qid, it in items.items():
        q = it['q']; full_label(it)
        if q['type'] == 'single' and q['answer'] not in 'ABCDE'[:len(q.get('choices') or [])]:
            errs.append(qid + ' 答案不在選項內')
    if errs: raise SystemExit('\n'.join(errs))


def build(check_only=False):
    cfg = json.load(io.open(CFG, encoding='utf-8'))
    items = load(); misc = load_misc()
    validate(cfg, items, misc)
    total = len(items); ntop = len(cfg['topics'])
    if check_only:
        print('OK：老師課堂題 %d 題全部歸位，%d 個考點，零碎速記 %d 行' % (total, ntop, len(misc))); return
    sec_title = {s['id']: s['title'] for s in cfg['sections']}

    def qbtn(q, cls='qb', label=None):
        return '<button type="button" class="%s" data-q="%s">%s</button>' % (cls, esc(q), esc(label or short_label(items[q])))

    def example_html(qid):
        it = items[qid]
        return E.ex_slot(qid, esc(short_label(it)), esc(full_label(it)))

    toc = []; secs = []; n_in_topics = 0; rank = 0
    for s in cfg['sections']:
        tops = [t for t in cfg['topics'] if t['section'] == s['id']]
        tops = sorted(tops, key=lambda t: (-len(t['qids']), cfg['topics'].index(t)))
        if not tops: continue
        cards = []; nq = 0
        for t in tops:
            n = len(t['qids']); nq += n; rank += 1
            lvl = 'hot' if n >= HOT else ('common' if n >= COMMON else '')
            badge = {'hot': '<span class="badge hot">🔥 高頻</span>', 'common': '<span class="badge common">常考</span>'}.get(lvl, '')
            others = [q for q in t['qids'] if q != t['example']]
            cards.append(('<article class="tp %s" id="t-%s" data-n="%d" data-sec="%s">'
                          '<div class="tp-h"><span class="rk">#%d</span><h3>%s</h3></div>'
                          '<div class="tp-m"><span class="ut">%s</span>%s<span class="cnt">老師課堂題出現 <b>%d</b> 次</span></div>'
                          '<div class="rule"><span class="rule-k">🔑 判斷口訣</span>%s</div>%s'
                          '<div class="others"><p class="others-h">其他同考點題目（%d 題，點題號看題目）</p>'
                          '<div class="qbs">%s</div></div></article>') % (
                lvl, t['id'], n, s['id'], rank, esc(t['title']), esc(s['title'].split(' ')[0]), badge, n,
                esc(t['rule']), example_html(t['example']), len(others), ''.join(qbtn(q) for q in others)))
        n_in_topics += nq
        toc.append('<a href="#s-%s">%s<span class="c">%d</span></a>' % (s['id'], esc(s['title'].split('（')[0].split(' ')[0]), nq))
        secs.append('<section class="sec" id="s-%s"><h2>%s<small>%d 個考點・%d 題</small></h2>%s</section>' % (
            s['id'], esc(s['title']), len(tops), nq, ''.join(cards)))

    # ---- 零碎考點速記表（依單元） ----
    rows = {}
    for m in misc: rows.setdefault(sec_of_set(items[m['qid']]['set']), []).append(m)
    mh = []
    for s in cfg['sections']:
        rs = rows.get(s['id'])
        if not rs: continue
        li = []
        for m in rs:
            q = items[m['qid']]['q']; a = ans_text(q)
            tail = ('（答 %s）' % a) if a is not None else ''
            li.append('<li><span class="mk">%s</span><span class="ma">→ %s%s</span><span class="ms">（%s）</span>%s</li>' % (
                esc(m['kw']), esc(m['ans']), esc(tail), esc(short_label(items[m['qid']])), qbtn(m['qid'], 'qb see', '看題目')))
        mh.append('<h3 class="mu">%s<small>%d 題</small></h3><ul class="misc">%s</ul>' % (esc(s['title']), len(rs), ''.join(li)))
    toc.append('<a href="#b-misc">零碎速記<span class="c">%d</span></a>' % len(misc))
    secs.append('<section class="sec" id="b-misc"><h2>🧩 零碎考點速記表<small>%d 題</small></h2>'
                '<p class="lead">口訣套不到的單獨細節題，一題一行：題目關鍵字 → 答案。按「看題目」看完整題目與詳解。</p>%s</section>' % (len(misc), ''.join(mh)))

    page = template().replace('%%TOC%%', ''.join(toc)).replace('%%SECS%%', '\n'.join(secs)).replace('%%APPV%%', E.APPV).replace('%%FONT%%', E.FONT)
    nsingle = sum(1 for i in items.values() if i['q']['type'] == 'single')
    for k, v in {'TOTAL': total, 'NT': ntop, 'NM': len(misc), 'NTOP': n_in_topics, 'NSINGLE': nsingle,
                 'NOTHER': total - nsingle, 'HOTN': HOT, 'COMN': COMMON, 'HOT1': HOT - 1}.items():
        page = page.replace('%%' + k + '%%', str(v))
    if '%%' in page: raise SystemExit('模板還有沒替換的欄位')
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(page)

    L = ['# 老師課堂題考點清單（生理光學期末）', '',
         '由 tools/final-exam-qa/class_points.py 產生。範圍：題庫中「%s」全部 %d 題（含各單元簡報例題與幾何光學）；'
         '每題只歸一個考點，口訣套不到的放零碎速記。' % (SCOPE, total), '']
    for s in cfg['sections']:
        tops = sorted([t for t in cfg['topics'] if t['section'] == s['id']], key=lambda t: (-len(t['qids']), cfg['topics'].index(t)))
        if not tops: continue
        L.append('## ' + s['title']); L.append('')
        for t in tops:
            L.append('### %s（%d 題）' % (t['title'], len(t['qids'])))
            L.append('- 口訣：' + t['rule'])
            L.append('- 例題：' + t['example'])
            L.append('- 題目：' + '；'.join('%s〔%s〕' % (short_label(items[q]), q) for q in t['qids'])); L.append('')
    L += ['## 零碎考點速記（%d 題）' % len(misc)] + ['- %s → %s（%s〔%s〕）' % (m['kw'], m['ans'], short_label(items[m['qid']]), m['qid']) for m in misc] + ['']
    os.makedirs(os.path.dirname(MD), exist_ok=True)
    io.open(MD, 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
    print('寫入', os.path.relpath(OUT, ROOT), '與', os.path.relpath(MD, ROOT), '：%d 題，%d 個考點（%d 題），零碎 %d' % (total, ntop, n_in_topics, len(misc)))


def rep(s, old, new):
    if s.count(old) != 1: raise SystemExit('模板替換點找不到或不唯一：' + old[:60])
    return s.replace(old, new)


def template():
    t = E.TEMPLATE
    t = rep(t, '<title>國考考點總整理｜生理光學期末</title>', '<title>老師課堂題考點總整理｜生理光學期末</title>')
    t = rep(t, '<!-- 本頁由 tools/final-exam-qa/exam_points.py 產生，請改 exam-points.json／exam-points-misc.txt 或題庫後重跑，不要手改 -->',
            '<!-- 本頁由 tools/final-exam-qa/class_points.py 產生，請改 class-points.json／class-points-misc.txt 或題庫後重跑，不要手改 -->')
    t = rep(t, '<h1>🎯 國考考點總整理<small>生理光學期末・單元六～十二</small></h1>',
            '<h1>🧑‍🏫 老師課堂題考點總整理<small>生理光學期末・幾何光學＋單元六～十二</small></h1>')
    a = t.index('  <div class="hero">'); b = t.index('  </div>\n  %%SECS%%')
    t = t[:a] + '''  <div class="hero">
    <p><b>用法：先背每個考點的「🔑 判斷口訣」</b>——看到題目裡的關鍵字，就知道選什麼、怎麼算。各區內考點依出現次數由多到少排。</p>
    <p>範圍：題庫「老師課堂題（講義原題）」全部 <b>%%TOTAL%%</b> 題（含各單元習題演練、講義例題與簡報例題，幾何光學單元一～五也在內；單選 %%NSINGLE%% 題、填答與計算問答 %%NOTHER%% 題）。歸成 <b>%%NT%%</b> 個考點（%%NTOP%% 題），每題只算在一個考點；口訣套不到的單獨細節題（%%NM%% 題）放在最下面「零碎考點速記表」。同一題在兩個單元的講義都出現時，兩題都列出。</p>
    <p>🔥 高頻＝%%HOTN%% 次以上、常考＝%%COMN%%～%%HOT1%% 次。代表例題可以直接作答，作答後才顯示答案與詳解（計算／問答題按「揭曉答案」看題庫參考答案再自評）；題號按鈕會開刷題地牢的「題目練習」視窗。按「☆ 收藏」收進刷題地牢的收藏清單（和 App 同一份，登入雲端同步時會一起同步）。題目一律照題庫原文。</p>
''' + t[b:]
    t = rep(t, '<p class="foot">資料來源：題庫 content/bank/physopt（國考題的題幹、選項、答案照考選部試題；老師抓的照老師的國考複習網站）。詳解為本站自編。次數是過去國考的出題次數，不代表期末考一定會考。</p>',
            '<p class="foot">資料來源：題庫 content/bank/physopt 的「老師課堂題（講義原題）」（題目來自老師講義與簡報，出處照題目開頭的標示）。詳解為本站自編。次數是老師課堂題裡的出現次數，不代表期末考一定會考。</p>')
    t = rep(t, 'window.EXAM_POINTS = {', 'window.CLASS_POINTS = {')
    return t


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(); ap.add_argument('--check', action='store_true')
    a = ap.parse_args(); build(a.check)
    import sheet_lessons; sheet_lessons.build(a.check)   # 同步學習模式原生課（points／class 兩課）
