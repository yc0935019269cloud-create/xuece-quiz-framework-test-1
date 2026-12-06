"""期末考點總整理：第二模型盲解驗算。

用法：
  python tools/final-exam-qa/blind.py dump      # 從來源抽題（不含答案）→ tools/final-exam-qa/blind/
  python tools/final-exam-qa/blind.py compare   # 讀 blind/answers-1..4.json 和 key.json 比對
                                                # → docs/期末考點總整理/答案驗算.md

來源（只讀）：tools/final-exam-qa/src/*.json 的 example／check 步驟、
lab/physopt/final-a～d.html 每格 section.idea 裡的 div.ex 例題。
盲解者填 answers-N.json：{代號: {"answer": "...", "work": "一句話理由或算式"}}。
純標準函式庫。
"""
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'tools' / 'final-exam-qa' / 'src'
LAB = ROOT / 'lab' / 'physopt'
OUT = ROOT / 'tools' / 'final-exam-qa' / 'blind'
REPORT = ROOT / 'docs' / '期末考點總整理' / '答案驗算.md'

GROUPS = {
    1: [('L', '10-info'), ('L', '21-u6'), ('L', '22-u7u8'), ('L', '23-u9')],
    2: [('L', '31-u11'), ('P', 'final-b')],
    3: [('L', '41-u12'), ('P', 'final-c')],
    4: [('L', '51-geo'), ('P', 'final-a'), ('P', 'final-d')],
}
LETTERS = 'ABCDEFGH'
LEAK_RE = re.compile(r'答\s*[:：]|答案|正解|故選|所以選|應選|∴|提示[:：]|詳解')
CHOICE_RE = re.compile(r'[（(]\s*([A-H])\s*[)）]')


def norm(s):
    return unicodedata.normalize('NFKC', str(s)).strip()


# ---------- 文字課片段 ----------
SRC_HINT = re.compile(r'\d|自編|老師|國考|題庫|期中')


def source_of(title, problem):
    """出處：例題標題「出處：重點」的前半（要像出處），否則題幹結尾的括號。"""
    t = title or ''
    if '：' in t:
        cand = t.split('：', 1)[0].strip()
        if SRC_HINT.search(cand):
            return cand
    m = re.search(r'[（(]([^（）()]*(?:題|自編|老師)[^（）()]*)[)）]\s*$', (problem or '').strip())
    return m.group(1).strip() if m else '（見題幹）'


def detect_type(text, n_choices):
    if n_choices >= 2:
        if re.search(r'多選|複選|哪幾|哪些|何者正確（多選）|選出所有', text):
            return '多選'
        return '單選'
    return '計算'


def choices_in(text):
    return sorted(set(CHOICE_RE.findall(norm(text))))


def letters_from(ans_text):
    found = CHOICE_RE.findall(norm(ans_text))
    if not found:
        m = re.fullmatch(r'\s*([A-H]{1,8})\s*', norm(ans_text))
        if m:
            found = list(m.group(1))
    return found


def example_item(code, title, problem, answer_text, source, where):
    """回傳 (question, key)；example 與 3D 例題共用。"""
    ch = choices_in(problem)
    qtype = detect_type(problem, len(ch))
    key_ans = answer_text.strip()
    note = ''
    if qtype in ('單選', '多選'):
        lets = letters_from(answer_text)
        lets = [x for x in dict.fromkeys(lets) if x in ch] or lets
        lead = re.match(r'\s*[（(]\s*([A-H])\s*[)）]', norm(answer_text))
        if qtype == '單選' and len(lets) > 1 and lead:
            lets = [lead.group(1)]   # 答案開頭就是選項，後面括號是誘答說明
        if qtype == '單選' and len(lets) == 1:
            key_ans = lets[0]
        elif qtype == '多選' and lets:
            key_ans = ''.join(sorted(set(lets)))
        elif len(lets) > 1 and qtype == '單選':
            note = '答案文字有多個選項字母，需人工'
        else:
            note = '答案文字找不到選項字母，需人工'
    q = {'code': code, 'type': qtype, 'source': source, 'stem': problem.strip(), 'choices': None}
    k = {'answer': key_ans, 'answer_text': answer_text.strip(), 'type': qtype,
         'source': source, 'where': where}
    if note:
        k['note'] = note
    return q, k


def lesson_items(stem):
    data = json.loads((SRC / f'{stem}.json').read_text(encoding='utf-8'))
    items = []
    for les in data:
        lid = les.get('id', '?')
        for i, s in enumerate(les.get('steps', [])):
            t = s.get('type')
            where = f'src/{stem}.json 課 {lid}「{les.get("title", "")}」第 {i} 步'
            if t == 'example':
                code = f'L:{stem}:{lid}:step{i}:example'
                title = s.get('title', '')
                q, k = example_item(code, title, s.get('problem', ''), s.get('answer', ''),
                                    source_of(title, s.get('problem', '')), where + f'（例題「{title}」）')
                items.append((q, k))
            elif t == 'check':
                code = f'L:{stem}:{lid}:step{i}:check'
                kind = s.get('kind')
                choices = s.get('choices') or []
                ans = s.get('answer')
                qtype = {'single': '單選', 'multi': '多選', 'tf': '是非', 'fill': '填答'}.get(kind, kind)
                if kind == 'single':
                    key_ans = LETTERS[ans] if isinstance(ans, int) else norm(ans)
                elif kind == 'multi':
                    if isinstance(ans, list):
                        key_ans = ''.join(sorted(LETTERS[a] if isinstance(a, int) else norm(a) for a in ans))
                    else:
                        key_ans = ''.join(sorted(norm(ans).upper()))
                elif kind == 'tf':
                    key_ans = bool(ans)
                elif kind == 'fill':
                    key_ans = ans if isinstance(ans, list) else [ans]
                else:
                    key_ans = ans
                q = {'code': code, 'type': qtype, 'source': '自編檢核題（課程檢核）',
                     'stem': s.get('q', '').strip(), 'choices': choices if kind in ('single', 'multi') else None}
                k = {'answer': key_ans, 'type': qtype, 'source': '課程檢核題', 'where': where + '（檢核題）'}
                items.append((q, k))
    return items


# ---------- 3D 頁 ----------
SUB = str.maketrans('0123456789+-−()=aeoxnmt', '₀₁₂₃₄₅₆₇₈₉₊₋₋₍₎₌ₐₑₒₓₙₘₜ')
SUP = str.maketrans('0123456789+-−()=n', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁽⁾⁼ⁿ')


def html_text(frag):
    f = frag
    f = re.sub(r'<span class="fr"><span>(.*?)</span><span>(.*?)</span></span>', r'(\1)/(\2)', f, flags=re.S)
    f = re.sub(r'<sub>(.*?)</sub>', lambda m: html.unescape(re.sub('<[^>]+>', '', m.group(1))).translate(SUB), f, flags=re.S)
    f = re.sub(r'<sup>(.*?)</sup>', lambda m: html.unescape(re.sub('<[^>]+>', '', m.group(1))).translate(SUP), f, flags=re.S)
    f = re.sub(r'<img[^>]*alt="([^"]*)"[^>]*>', r'［圖：\1］', f)
    f = re.sub(r'<img[^>]*>', '［圖］', f)
    f = re.sub(r'<br\s*/?>', '\n', f)
    f = re.sub(r'</(p|li|tr|div|h\d)>', '\n', f)
    f = re.sub(r'</t[dh]>', ' | ', f)
    f = re.sub(r'<b>(.*?)</b>', r'**\1**', f, flags=re.S)
    f = re.sub(r'<[^>]+>', '', f)
    f = html.unescape(f)
    lines = [re.sub(r'[ \t　]+', ' ', ln).strip() for ln in f.split('\n')]
    return '\n'.join(ln for ln in lines if ln)


def page_items(stem):
    text = (LAB / f'{stem}.html').read_text(encoding='utf-8')
    items, problems = [], []
    secs = list(re.finditer(r'<section class="idea"[^>]*\bid="([^"]+)"', text))
    for si, sm in enumerate(secs):
        end = secs[si + 1].start() if si + 1 < len(secs) else len(text)
        body = text[sm.start():end]
        sid = sm.group(1)
        exs = list(re.finditer(r'<div class="ex">', body))
        for ei, em in enumerate(exs, 1):
            eend = exs[ei].start() if ei < len(exs) else len(body)
            blk = body[em.start():eend]
            code = f'P:{stem}:{sid}:ex{ei}'
            h3 = re.search(r'<h3>(.*?)</h3>', blk, re.S)
            src_m = re.search(r'<span class="src">(.*?)</span>', h3.group(1), re.S) if h3 else None
            source = html_text(src_m.group(1)) if src_m else ''
            source = re.sub(r'^出處[:：]\s*', '', source)
            title = html_text(re.sub(r'<span class="src">.*?</span>', '', h3.group(1), flags=re.S)) if h3 else ''
            start = h3.end() if h3 else len('<div class="ex">')
            stops = [m.start() for m in (re.search(p, blk[start:], re.S) for p in
                     (r'<ol\b', r'<p class="ans"', r'<details\b', r'<button\b')) if m]
            qhtml = blk[start:start + min(stops)] if stops else blk[start:]
            problem = html_text(qhtml)
            ans_m = re.search(r'<p class="ans">(.*?)</p>', blk, re.S)
            ans = html_text(ans_m.group(1)) if ans_m else ''
            ans = re.sub(r'^答\s*[:：]\s*', '', ans)
            if not problem:
                problems.append(f'{code}：抽不到題目段落')
                continue
            if not ans:
                problems.append(f'{code}：找不到 .ans 答案')
            q, k = example_item(code, title, problem, ans, source,
                                f'lab/physopt/{stem}.html #{sid} 例題 {ei}「{title}」')
            items.append((q, k))
    return items, problems


# ---------- dump ----------
def render_q(q):
    out = [f'### {q["code"]}', '', f'- 題型：{q["type"]}', f'- 出處：{q["source"] or "（未標）"}', '', q['stem']]
    if q['choices']:
        out.append('')
        out += [f'({LETTERS[i]}) {c}' for i, c in enumerate(q['choices'])]
    out.append('')
    return '\n'.join(out)


HEADER = """# 期末考點總整理 盲解題目 第 {n} 份（共 {cnt} 題）

請獨立作答，不要查原教材。把答案填進 `answers-{n}.json`（由 `answers-template-{n}.json` 複製），
每題格式：`{{"answer": "...", "work": "一句話理由或算式"}}`。

- 單選：一個字母，例如 `"C"`；多選：字母串，例如 `"BDE"`
- 是非：`"是"` 或 `"否"`
- 填答／計算：數值（含正負號與單位），多個要求的量用「、」分開，例如 `"P = +2.50 D、f = 40 cm"`

---

"""


def dump():
    OUT.mkdir(parents=True, exist_ok=True)
    key, leaks, problems, stats = {}, [], [], []
    for n, srcs in GROUPS.items():
        qs = []
        for kind, stem in srcs:
            if kind == 'L':
                items = lesson_items(stem)
            else:
                items, pr = page_items(stem)
                problems += pr
            ne = sum(1 for q, _ in items if not q['code'].endswith(':check'))
            nc = len(items) - ne
            stats.append((n, stem, ne, nc))
            for q, k in items:
                if q['code'] in key:
                    problems.append(f'{q["code"]}：代號重複')
                key[q['code']] = k
                qs.append(q)
                txt = q['stem'] + '\n' + '\n'.join(q['choices'] or [])
                m = LEAK_RE.search(txt)
                if m:
                    a, b = max(0, m.start() - 20), m.end() + 30
                    leaks.append(f'- `{q["code"]}`：題幹出現「{m.group(0)}」…{txt[a:b]}…')
                if k.get('note'):
                    problems.append(f'{q["code"]}：{k["note"]}（原答案：{k["answer_text"]}）')
        (OUT / f'questions-{n}.md').write_text(
            HEADER.format(n=n, cnt=len(qs)) + '\n'.join(render_q(q) for q in qs), encoding='utf-8')
        (OUT / f'answers-template-{n}.json').write_text(
            json.dumps({q['code']: '' for q in qs}, ensure_ascii=False, indent=1), encoding='utf-8')
    (OUT / 'key.json').write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding='utf-8')
    lk = ['# 盲解題目可能洩漏答案的題幹', '']
    lk += leaks or ['（無）']
    lk += ['', '# 抽題問題', ''] + (problems or ['（無）'])
    (OUT / 'leaks.md').write_text('\n'.join(lk) + '\n', encoding='utf-8')
    print('份\t來源\t例題\t檢核題')
    for n, stem, ne, nc in stats:
        print(f'{n}\t{stem}\t{ne}\t{nc}')
    for n in GROUPS:
        print(f'questions-{n}.md：{sum(ne + nc for m, _, ne, nc in stats if m == n)} 題')
    print(f'總計 {len(key)} 題；leaks {len(leaks)}；抽題問題 {len(problems)}')
    for p in leaks + problems:
        print('  ', p)


# ---------- compare ----------
NUM_RE = re.compile(r'[+\-−]?\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?')


def nums(s):
    out = []
    s = re.sub(r'[₀-₉]+', '', str(s))   # 下標（U₁、P₂）不是數值
    for m in NUM_RE.finditer(norm(s).replace('−', '-').replace(',', '')):
        t = m.group(0).replace(' ', '')
        try:
            if '/' in t:
                a, b = t.split('/')
                out.append(float(a) / float(b))
            else:
                out.append(float(t))
        except (ValueError, ZeroDivisionError):
            pass
    return out


def close(a, b):
    if (a < 0) != (b < 0) and abs(a) > 1e-12 and abs(b) > 1e-12:
        return False
    return abs(a - b) <= 0.015 or abs(a - b) <= 0.01 * max(abs(a), abs(b))


def letters_of(s):
    s = norm(s).upper()
    lets = CHOICE_RE.findall(s)
    if not lets:
        lets = re.findall(r'[A-H]', re.sub(r'[^A-H]', ' ', s)) if re.fullmatch(r'[\sA-H,、，和及與;；/]+', s) else []
    return set(lets)


def parse_tf(s):
    s = norm(s).lower()
    if s in ('是', '對', 'true', 't', 'o', '○', 'yes', 'y', '正確', '✓', '1'):
        return True
    if s in ('否', '錯', 'false', 'f', 'x', '×', 'no', 'n', '錯誤', '✗', '0', '不對'):
        return False
    return None


def judge(k, a):
    """回傳 '一致'／'不一致'／'需人工'。"""
    t, key = k['type'], k['answer']
    if k.get('note'):
        return '需人工'
    if t == '單選':
        got = letters_of(a)
        if len(got) != 1:
            return '需人工'
        return '一致' if got == {norm(key).upper()} else '不一致'
    if t == '多選':
        got = letters_of(a)
        if not got:
            return '需人工'
        return '一致' if got == set(norm(key).upper()) else '不一致'
    if t == '是非':
        v = parse_tf(a)
        if v is None:
            return '需人工'
        return '一致' if v == key else '不一致'
    if t == '填答':
        keys = key if isinstance(key, list) else [key]
        na = re.sub(r'\s', '', norm(a)).lower()
        if any(re.sub(r'\s', '', norm(x)).lower() == na for x in keys):
            return '一致'
        an = nums(a)
        kn = [nums(x) for x in keys]
        if an and any(kv for kv in kn):
            if any(kv and close(an[0], kv[0]) for kv in kn):
                return '一致'
            return '不一致'
        return '需人工'
    # 計算：每個原答案數字都要在盲解答案裡找到
    kn, an = nums(key), nums(a)
    if not kn or not an:
        return '需人工'
    hit = [any(close(x, y) for y in an) for x in kn]
    if all(hit):
        return '一致'
    if not any(hit):
        return '不一致'
    return '需人工'


def show(v):
    if isinstance(v, bool):
        return '是' if v else '否'
    if isinstance(v, list):
        return ' ／ '.join(map(str, v))
    return str(v)


def cell(s):
    return str(s).replace('|', '｜').replace('\n', ' ')


def compare():
    key = json.loads((OUT / 'key.json').read_text(encoding='utf-8'))
    stems = {}
    for n in GROUPS:
        qmd = OUT / f'questions-{n}.md'
        if qmd.exists():
            for blk in qmd.read_text(encoding='utf-8').split('\n### ')[1:]:
                code, _, rest = blk.partition('\n')
                body = rest.split('\n\n', 2)
                stems[code.strip()] = body[2] if len(body) > 2 else rest
    answers = {}
    for n in GROUPS:
        p = OUT / f'answers-{n}.json'
        if p.exists():
            answers.update(json.loads(p.read_text(encoding='utf-8')))
    res = {'一致': [], '不一致': [], '需人工': [], '未作答': []}
    for code, k in key.items():
        a = answers.get(code)
        if isinstance(a, str):
            a = {'answer': a, 'work': ''}
        if not a or not str(a.get('answer', '')).strip():
            res['未作答'].append((code, k, None))
            continue
        res[judge(k, str(a['answer']))].append((code, k, a))
    extra = sorted(set(answers) - set(key))

    def stem60(code):
        s = re.sub(r'\s+', ' ', stems.get(code, '')).strip()
        return s[:60] + ('…' if len(s) > 60 else '')

    lines = ['# 期末考點總整理：答案驗算（第二模型盲解）', '',
             '由 `python tools/final-exam-qa/blind.py compare` 產生；題目與原答案見 `tools/final-exam-qa/blind/`。', '',
             f'- 總題數：{len(key)}', f'- 一致：{len(res["一致"])}', f'- 不一致：{len(res["不一致"])}',
             f'- 需人工：{len(res["需人工"])}', f'- 尚未作答：{len(res["未作答"])}', '']
    if extra:
        lines += [f'- 答案檔裡有 key 沒有的代號（題目可能已改）：{", ".join(extra)}', '']
    for name in ('不一致', '需人工'):
        lines += [f'## {name}清單', '']
        if not res[name]:
            lines += ['（無）', '']
            continue
        lines += ['| 代號 | 題幹 | 原答案 | 盲解答案 | 盲解理由 |', '|---|---|---|---|---|']
        for code, k, a in res[name]:
            orig = show(k['answer'])
            if k.get('answer_text') and k['answer_text'] != orig:
                orig += f'（{k["answer_text"]}）'
            lines.append(f'| `{code}` | {cell(stem60(code))} | {cell(orig)} | {cell(a.get("answer", ""))} | {cell(a.get("work", ""))} |')
        lines.append('')
    lines += ['## 尚未作答清單', '']
    lines += [f'- `{c}`' for c, _, _ in res['未作答']] or ['（無）']
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'總題數 {len(key)}：一致 {len(res["一致"])}、不一致 {len(res["不一致"])}、'
          f'需人工 {len(res["需人工"])}、未作答 {len(res["未作答"])}')
    print(f'報告：{REPORT}')
    return 1 if res['不一致'] or res['未作答'] else 0


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'dump':
        dump()
    elif cmd == 'compare':
        sys.exit(compare())
    else:
        print(__doc__)
        sys.exit(2)
