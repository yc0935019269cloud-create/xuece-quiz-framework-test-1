"""抓老師國考複習網站（公開首頁內嵌資料）並存成 data/teacher/site-physio-raw.json。

網站：https://mmu-optometry-review.lichungliu.workers.dev/
題目、章節對應（UMAP）、章節資料（UNITS）都內嵌在首頁 HTML 的 <script> 常數裡，
不需登入；本工具只讀這一頁公開內容。

用法：python -X utf8 tools/teacher-bank/fetch.py [已下載的 html 路徑]
"""
import json, os, sys, urllib.request, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
URL = 'https://mmu-optometry-review.lichungliu.workers.dev/'
OUT = os.path.join(ROOT, 'data', 'teacher', 'site-physio-raw.json')


def get_html():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if a:
        return open(a[0], encoding='utf8').read()
    req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=60).read().decode('utf8')


def main():
    t = get_html()
    dec = json.JSONDecoder()
    res = {}
    for name in ['VO_QS', 'UNITS', 'UMAP']:
        key = 'const %s = ' % name
        i = t.find(key)
        if i < 0:
            sys.exit('找不到 ' + name + '（網站改版？）')
        res[name] = dec.raw_decode(t, i + len(key))[0]
    phys = [q for q in res['VO_QS'] if any(9 <= n <= 16 for n in res['UMAP'].get(q['id'], []))]
    if '--all' not in sys.argv:
        res['VO_QS'] = phys
        res['UMAP'] = {q['id']: res['UMAP'][q['id']] for q in phys}
    units = [{k: u.get(k) for k in ('n', 'title', 'en', 'mix')} for u in res['UNITS']]
    out = {
        'source': URL,
        'fetched': datetime.date.today().isoformat(),
        'note': '只存網站「生理光學」第 1～8 章（章節代號 9～16）對應的題目（網站「視覺光學」共 800 題，加 --all 才全存）。網站題目沒有詳解欄位。',
        'chapters': units,
        'umap': res['UMAP'],
        'questions': res['VO_QS'],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('questions', len(out['questions']), '->', OUT)


if __name__ == '__main__':
    main()
