"""組合 OSLO 科目：
1. interactive/*.html 的 /*ENGINE*/ 換成 engine.js → dist/*.html（單檔、離線，可直接 file:// 開）
2. src/oslo-*.json 裡 interactive 步驟的 "html_src": "xxx.html" 換成完整 HTML → content/learn/oslo/
用法：python tools/oslo-qa/assemble.py
"""
import glob, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ENGINE = open(os.path.join(HERE, 'engine.js'), encoding='utf-8').read()
ENGINE = ENGINE.replace("if (typeof module !== 'undefined') module.exports = OS;", '')

os.makedirs(os.path.join(HERE, 'dist'), exist_ok=True)
html = {}
for f in glob.glob(os.path.join(HERE, 'interactive', '*.html')):
    s = open(f, encoding='utf-8').read().replace('/*ENGINE*/', ENGINE)
    assert 'http://' not in s and 'https://' not in s and '<link' not in s, f'{f} 有外部資源'
    name = os.path.basename(f)
    html[name] = s
    open(os.path.join(HERE, 'dist', name), 'w', encoding='utf-8', newline='\n').write(s)
    print('dist/' + name, len(s), 'bytes')

out_dir = os.path.join(ROOT, 'content', 'learn', 'oslo')
os.makedirs(out_dir, exist_ok=True)
for f in sorted(glob.glob(os.path.join(HERE, 'src', 'oslo-*.json'))):
    pack = json.load(open(f, encoding='utf-8'))
    for L in pack['lessons']:
        for st in L['steps']:
            if st.get('type') == 'interactive' and 'html_src' in st:
                st['html'] = html[st.pop('html_src')]
    dst = os.path.join(out_dir, os.path.basename(f))
    json.dump(pack, open(dst, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print('content/learn/oslo/' + os.path.basename(f))
