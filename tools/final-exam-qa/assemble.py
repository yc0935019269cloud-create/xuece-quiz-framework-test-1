# -*- coding: utf-8 -*-
"""把 tools/final-exam-qa/src/ 的片段組成 content/learn/physopt/physopt-final-review.json。

用法：python tools/final-exam-qa/assemble.py [--allow-missing]
- src/00-header.json：單元欄位（不含 lessons）
- src/NN-*.json：每個檔案是「課（lesson）物件的陣列」，依檔名排序接起來
- --allow-missing：launch 的網頁還不存在、或片段檔還沒寫好時跳過（只給製作中使用，不能當完成檢查）
直接改 content 的 JSON 會在下次執行時被覆寫，請改 src/。
"""
import io, json, os, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'tools', 'final-exam-qa', 'src')
OUT = os.path.join(ROOT, 'content', 'learn', 'physopt', 'physopt-final-review.json')
ORDER = ['10-info', '15-formula', '16-points', '17-class', '20-launch-a', '21-u6', '22-u7u8', '23-u9', '30-launch-b', '31-u11',
         '40-launch-c', '41-u12', '50-launch-d', '51-geo', '60-cram']


def load(name):
    with io.open(os.path.join(SRC, name + '.json'), encoding='utf-8') as f:
        return json.load(f)


def main():
    allow = '--allow-missing' in sys.argv
    pack = load('00-header')
    lessons, seen = [], set()
    extra = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(SRC, '*.json')))
    unknown = [n for n in extra if n != '00-header' and n not in ORDER]
    if unknown:
        sys.exit('src/ 裡有不在 ORDER 清單的片段：%s' % ', '.join(unknown))
    for name in ORDER:
        path = os.path.join(SRC, name + '.json')
        if not os.path.exists(path):
            if allow:
                print('skip (missing):', name); continue
            sys.exit('缺少片段：%s.json' % name)
        part = load(name)
        if not isinstance(part, list):
            sys.exit('%s.json 必須是課物件的陣列' % name)
        for les in part:
            if les.get('launch') and not os.path.exists(os.path.join(ROOT, les['launch'])):
                if allow:
                    print('skip (launch page missing):', les['id']); continue
                sys.exit('launch 找不到檔案：%s' % les['launch'])
            if les['id'] in seen:
                sys.exit('課 id 重複：%s' % les['id'])
            seen.add(les['id']); lessons.append(les)
    pack['lessons'] = lessons
    text = json.dumps(pack, ensure_ascii=False, indent=1) + '\n'
    if '???' in text or '�' in text:
        sys.exit('內容裡有「???」或亂碼，請檢查片段檔')
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    print('lessons:', len(lessons), '->', os.path.relpath(OUT, ROOT))


if __name__ == '__main__':
    main()
