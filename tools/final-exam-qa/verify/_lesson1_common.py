# -*- coding: utf-8 -*-
"""驗算腳本共用：讀題庫、檢查題號與官方答案、讀片段 JSON。只用標準函式庫。"""
import glob, io, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BANK = os.path.join(ROOT, 'content', 'bank', 'physopt')
SRC = os.path.join(ROOT, 'tools', 'final-exam-qa', 'src')
_Q = None


def bank():
    global _Q
    if _Q is None:
        _Q = {}
        for f in glob.glob(os.path.join(BANK, '**', '*.json'), recursive=True):
            d = json.load(io.open(f, encoding='utf-8'))
            if not isinstance(d, dict) or 'questions' not in d:
                continue
            sid = d['set']['id']
            for q in d['questions']:
                _Q['%s-%s' % (sid, q['n'])] = q
    return _Q


def check_q(qid, ans):
    q = bank().get(qid)
    assert q is not None, '題號不存在：' + qid
    ex = q.get('explain') or ''
    ex = ex if isinstance(ex, str) else '\n'.join(ex)
    assert '答案疑義' not in ex, '有答案疑義：' + qid
    assert str(q.get('answer')) == str(ans), '%s 題庫答案 %s ≠ 採用 %s' % (qid, q.get('answer'), ans)
    print('  [bank] %-36s 官方 %s ＝ 採用 %s' % (qid, q.get('answer'), ans))


def frag(name):
    return json.load(io.open(os.path.join(SRC, name + '.json'), encoding='utf-8'))


def steps(name):
    out = []
    for les in frag(name):
        out.extend(les['steps'])
    return out


def practice_ids(name):
    ids = []
    for s in steps(name):
        if s['type'] == 'practice':
            ids.extend(s.get('qids', []))
    return ids


def check_answers(name, expect):
    """expect：依出現順序列出每題 check 的答案，逐一比對片段內容。"""
    got = [s['answer'] for s in steps(name) if s['type'] == 'check']
    assert len(got) == len(expect), '%s check 數 %d ≠ %d' % (name, len(got), len(expect))
    for g, e in zip(got, expect):
        if isinstance(g, list):
            assert e in g, '%s 答案 %s 不在 %s' % (name, e, g)
        else:
            assert g == e, '%s 答案 %s ≠ %s' % (name, g, e)


def check_orig(name, title_key, qid):
    """原題保真：標題含 title_key 的 example，題幹＋選項須和題庫原題逐字相同（只去掉【出處】前綴）。"""
    import re
    q = bank()[qid]
    stem = re.sub(r'^【[^】]*】\s*', '', q['stem']).strip()
    opts = ' '.join('(%s) %s' % ('ABCDEFG'[i], c) for i, c in enumerate(q['choices']))
    want = stem + opts
    exs = [s for s in steps(name) if s['type'] == 'example' and title_key in s['title']]
    assert len(exs) == 1, '%s 找不到唯一例題：%s' % (name, title_key)
    got = exs[0]['problem']
    rest = got[len(stem):] if got.startswith(stem) else None   # 題幹與 (A) 之間的空白只是排版
    assert rest is not None and rest.lstrip(' ').startswith(opts + '（'), \
        '%s 原題不一致 %s\n  題庫：%s\n  片段：%s' % (name, qid, want, got)
    print('  [orig] %-36s 題幹與選項逐字相同' % qid)


def text_scan(name):
    t = json.dumps(frag(name), ensure_ascii=False)
    assert '???' not in t and '�' not in t, name + ' 有亂碼'
    for bad in ('承上題', '上例', '上題'):
        for s in steps(name):
            if s['type'] == 'check':
                assert bad not in s['q'], name + ' check 含「%s」' % bad
