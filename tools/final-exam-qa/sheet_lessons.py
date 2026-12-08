"""把「國考考點總整理」「老師課堂題考點總整理」兩個獨立頁（lab/physopt/exam-points.html、class-points.html）
轉成學習模式原生課程的 sheet 步驟，寫進 content/learn/physopt/physopt-final-review.json 的 points、class 兩課。

- 獨立頁本身保留（備援網址），本腳本只讀它：取出目錄、正文與樣式；樣式全部加上 .psheet 前綴，只影響這兩課。
- exam_points.py／class_points.py 重產頁面後會自動呼叫本腳本；也可單獨執行。--check 只檢查 JSON 是否已同步。
"""
import io, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
UNIT = os.path.join(ROOT, 'content', 'learn', 'physopt', 'physopt-final-review.json')
PAGES = [('points', 'lab/physopt/exam-points.html'), ('class', 'lab/physopt/class-points.html')]
KAI = '"DFKai-SB", "BiauKai", "標楷體", "Kaiti TC", serif'


# 換成刷題地牢 App 的配色與像素風（方角、粗黑框、內框亮邊、虛線重點框）；字型仍維持整頁標楷體
APP_LOOK = '''
.psheet { --bg:#221a2e; --panel:#2d2340; --panel2:#3b2f52; --line:#5a4a78; --text:#f3e9d2; --dim:#a99bbd; --gold:#ffcf4a; --cyan:#4fa8ff; --red:#ec5454; --green:#62d66e; --violet:#b98bff; background: transparent; }
.psheet .stick { background: rgba(34,26,46,.97); border-bottom: 3px solid #0b0810; border-radius: 0; }
.psheet .toc a { border-radius: 0; border: 2px solid #0b0810; background: var(--panel2); color: var(--text); box-shadow: inset -2px -2px 0 rgba(0,0,0,.35), inset 2px 2px 0 rgba(255,255,255,.12); }
.psheet .toc a.t { color: var(--gold); }
.psheet .toc a:hover { border-color: #0b0810; filter: brightness(1.15); }
.psheet .sec h2 { color: var(--gold); text-shadow: 2px 2px 0 #000; border-bottom: 3px solid var(--line); }
.psheet .tp { border-radius: 0; background: var(--panel); border: 4px solid #0b0810; box-shadow: inset 0 0 0 3px var(--line), 0 4px 0 rgba(0,0,0,.3); }
.psheet .tp.hot { border-left: 8px solid var(--red); }
.psheet .tp.common { border-left: 8px solid var(--gold); }
.psheet .tp-h h3 { color: var(--gold); }
.psheet .rule { border-radius: 0; background: rgba(255,207,74,.12); border: 3px dashed var(--gold); }
.psheet .ex { border-radius: 0; background: var(--bg); border: 3px solid #0b0810; box-shadow: inset 0 0 0 2px var(--line); }
.psheet .ut, .psheet .tag, .psheet .ptag { border-radius: 0; border-width: 2px; background: #0b0810; }
.psheet .badge { border-radius: 0; }
.psheet .qb, .psheet .btn { border-radius: 0; border: 2px solid #0b0810; background: var(--panel2); color: var(--text); box-shadow: inset -2px -2px 0 rgba(0,0,0,.35), inset 2px 2px 0 rgba(255,255,255,.15); }
.psheet .qb:hover, .psheet .qb:focus-visible { border-color: #0b0810; filter: brightness(1.2); }
.psheet .misc li { border-radius: 0; background: var(--panel); border: 3px solid #0b0810; box-shadow: inset 0 0 0 2px var(--line); }
.psheet .misc .qb { color: var(--text); background: #2a4a78; }
.psheet .mu { color: var(--cyan); }
.psheet .ans > summary { border-radius: 0; }
.psheet pre, .psheet code { border-radius: 0; background: #17111f; }
.psheet table th { background: var(--panel2); }
.psheet th, .psheet td { border-color: var(--line); }
'''


def split_rules(css):
    """回傳 [(prelude, body)]；@media 的 body 是遞迴結果（list）。"""
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find('{', i)
        if j < 0: break
        pre = css[i:j].strip()
        depth, k = 1, j + 1
        while depth:
            if css[k] == '{': depth += 1
            elif css[k] == '}': depth -= 1
            k += 1
        body = css[j + 1:k - 1]
        out.append((pre, split_rules(body) if pre.startswith('@media') else body.strip()))
        i = k
    return out


def scope_sel(sel):
    s = sel.strip()
    if s in (':root', 'html', 'body'): return '.psheet'
    if s == 'body *': return '.psheet *'
    if s.startswith('html') or s.startswith('body'): return None
    if s.startswith('#modalRoot'): return '.psheet-mdl' + s[len('#modalRoot'):]
    return '.psheet ' + s


def scope(rules, ind=''):
    L = []
    for pre, body in rules:
        pre = re.sub(r'/\*.*?\*/', '', pre, flags=re.S).strip()
        if isinstance(body, list):
            inner = scope(body, ind + '  ')
            if inner: L.append(f'{ind}{pre} {{\n{inner}\n{ind}}}')
            continue
        if pre.startswith('.mdl') or 'mdl-open' in pre: continue      # 原頁自己的懸浮視窗，已改用 App 的題目練習視窗
        if pre == 'html, body': continue                                # height:auto，App 不需要
        if pre == 'html' and 'scroll-padding' in body: continue
        if pre == 'html, body, body *':                                 # 整頁標楷體 → 只限本課內容與從本課開的練習視窗
            L.append(f'{ind}.psheet, .psheet *, .psheet-mdl, .psheet-mdl * {{ {body} }}'); continue
        sels = [x for x in (scope_sel(s) for s in pre.split(',')) if x]
        if sels: L.append(f'{ind}{", ".join(sels)} {{ {body} }}')
    return '\n'.join(L)


def extract(path):
    t = io.open(os.path.join(ROOT, path), encoding='utf-8').read()
    css = re.search(r'<style>(.*?)</style>', t, re.S).group(1)
    toc = re.search(r'<nav class="toc".*?</nav>', t, re.S).group(0)
    main = re.search(r'<main class="wrap">(.*?)</main>', t, re.S).group(1)
    assert 'id="back"' not in main and '<script' not in main
    out = scope(split_rules(css))
    # 在 App 裡：目錄列黏在頂部工具列下面（.psheet 不能變成捲動容器，所以 overflow-x 用 clip）；正文不另設寬度（跟課程一樣寬）
    out += '\n.psheet { margin: 0 -4px; padding: 0 4px; border-radius: 12px; overflow: visible; overflow-x: clip; }\n.psheet .stick { top: var(--topbar-h, 0px); margin: 0 -4px; padding: 6px 4px 0; border-radius: 0 0 10px 10px; }\n.psheet .wrap { max-width: none; padding: 0; }\n'
    out += APP_LOOK
    html = f'<div class="stick">{toc}</div><div class="wrap">{main.strip()}</div>'
    return out, html


def build(check=False):
    raw = io.open(UNIT, encoding='utf-8').read()
    unit = json.loads(raw)
    changed = False
    for lid, path in PAGES:
        css, html = extract(path)
        L = next(l for l in unit['lessons'] if l['id'] == lid)
        title = re.sub(r'（單一頁面[^）]*）$', '', L['title']).strip()
        step = {'type': 'sheet', 'title': title, 'css': css, 'html': html, 'page': path}
        want = dict(L); want.pop('launch', None); want.pop('launchTag', None); want['title'] = title; want['steps'] = [step]
        if want != L:
            changed = True
            L.clear(); L.update(want)
    if check:
        print('sheet_lessons:', '需要重跑' if changed else '已同步'); return 1 if changed else 0
    if changed:
        ind = 2 if raw.startswith('{\n  "') else 1
        io.open(UNIT, 'w', encoding='utf-8', newline='\n').write(json.dumps(unit, ensure_ascii=False, indent=ind) + '\n')
    print('sheet_lessons:', '已寫入' if changed else '沒有變動', os.path.relpath(UNIT, ROOT))
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(build('--check' in sys.argv))
