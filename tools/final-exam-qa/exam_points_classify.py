# -*- coding: utf-8 -*-
"""國考重疊考點：把生理光學單元六～十二的國考題（本站「國考題（期末考範圍）」＋「老師抓的」）歸到考點並計數。

用法：python tools/final-exam-qa/exam_points_classify.py [--dump 輸出.json]
- 範圍：content/bank/physopt 下 path 第二層含「國考題（期末考範圍）」或「老師抓的」的題本。
- 去重：「老師抓的」題目詳解有「本站同題：【國考・第六～十二單元】…」或指向 s115b／s115c 題本者，
  與本站國考題是同一題，不重複計數；其他老師抓的題（含本站放在期中範圍的同題）各算一題。
- 每題只歸一個主考點：本站題依 tags 的優先序（PRIORITY），老師抓的題依 TS_TOPIC 人工對照（逐題讀過題幹）。
- 考點定義與例題在 tools/final-exam-qa/exam-points.json。
"""
import argparse, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CFG = os.path.join(ROOT, 'tools', 'final-exam-qa', 'exam-points.json')

# (tag 集合, 考點 id)：由上往下，第一個命中的就是主考點
PRIORITY = [
    ({'Purkinje 影像'}, 'u10-purkinje'),
    ({'Kappa 角'}, 'u10-angle'),
    ({'艾里斑', '繞射'}, 'u10-airy'),
    ({'紅綠測試'}, 'c-redgreen'),
    ({'波前像差', 'Zernike'}, 'u11-zernike'),
    ({'偏振', '馬呂斯定律', '布魯斯特角'}, 'u6-polar'),
    ({'抗反射膜', '干涉'}, 'u6-arcoat'),
    ({'瑞利散射', '米氏散射', '散射'}, 'u6-scatter'),
    ({'色像差', '縱向色像差', '橫向色像差'}, 'c-ca'),
    ({'阿貝數', '色散'}, 'c-abbe'),
    ({'反射率', '穿透率'}, 'u6-reflect'),
    ({'彗差'}, 'u11-coma'),
    ({'球面像差', '夜間近視'}, 'u11-sa'),
    ({'斜向像散', '鏡片傾斜'}, 'u11-tilt'),
    ({'場曲', '畸變', '非球面鏡片', '賽德爾像差'}, 'u11-field'),
    ({'對比敏感度', 'CSF', '空間頻率', '對比'}, 'u12-csf'),
    ({'logMAR', 'Snellen', '最小分辨角'}, 'u12-va'),
    ({'無水晶體'}, 'u8-aphakia'),
    ({'納普定律', '不等視', '視網膜影像大小'}, 'u8-knapp'),
    ({'近用加入度', '老花', 'Hofstetter'}, 'u9-presby'),
    ({'景深', '焦深'}, 'u9-dof'),
    ({'明視範圍'}, 'u9-range'),
    ({'調節需求'}, 'u9-demand'),
    ({'調節機轉', '近反射'}, 'u9-mech'),
    ({'調節幅度', '近點', '輻輳近點'}, 'u9-amp'),
    ({'頂點距離'}, 'u8-vertex'),
    ({'軸性屈光不正', '眼軸長', '屈光性屈光不正', '正視化', '屈光手術'}, 'u8-axial'),
    ({'角膜弧度儀', '超音波'}, 'u7-measure'),
    ({'針孔'}, 'u10-airy'),
    ({'角膜屈光力'}, 'u7-power'),
    ({'模型眼', '簡化眼', '等效屈光力', '折射率', '曲率半徑', '眼軸', '瞳孔'}, 'u7-model'),
]
# 只剩近視／遠視／遠點／正視這類一般標籤時，依題本所屬單元決定
FALLBACK = {'u8': 'u8-farpoint', 'u9': 'u9-amp', 'u7': 'u7-model'}

# 老師抓的、本站期末國考題本沒有的題：逐題讀題幹後的人工對照（題本 id 去掉前綴 physopt-teachersite-）
TS_TOPIC = {
    'u10-106111#12': 'u10-angle', 'u10-112110#5': 'u10-angle',
    'u10-106111#48': 'u10-purkinje', 'u10-106111#49': 'u10-purkinje', 'u10-109180#34': 'u10-purkinje',
    'u10-109180#42': 'u9-dof',
    'u11-106060#30': 'c-redgreen', 'u11-106111#10': 'u11-field', 'u11-106111#30': 'c-ca',
    'u11-109110#9': 'c-abbe', 'u11-109180#27': 'c-abbe', 'u11-109180#46': 'c-ca', 'u11-109180#48': 'c-abbe',
    'u11-113100#10': 'c-abbe', 'u11-115100#18': 'c-abbe', 'u11-115100#47': 'u11-sa', 'u11-115100#50': 'c-ca',
    'u12-106111#26': 'u10-airy', 'u12-112110#9': 'u6-tir',
    'u6-106060#11': 'u6-tir', 'u6-106111#16': 'u6-arcoat', 'u6-109110#13': 'u10-airy', 'u6-115100#14': 'u6-scatter',
    'u7-106060#19': 'u7-power', 'u7-106110#5': 'u7-power', 'u7-106111#4': 'u7-power', 'u7-106111#38': 'u7-power',
    'u7-107110#34': 'u7-power', 'u7-108110#35': 'u7-power', 'u7-109060#25': 'u7-power', 'u7-110111#2': 'u7-power',
    'u7-110111#36': 'u7-power', 'u7-111110#32': 'u7-power', 'u7-111110#35': 'u7-power', 'u7-115100#37': 'u7-power',
    'u7-106111#33': 'u7-power', 'u7-112110#6': 'u7-power', 'u7-108060#38': 'u7-power', 'u7-111110#31': 'u7-power',
    'u7-115100#32': 'u7-model', 'u7-106110#11': 'u7-nodal', 'u7-106111#42': 'u7-nodal',
    'u7-107060#35': 'u7-model', 'u7-109110#34': 'u7-model', 'u7-109180#32': 'u7-model', 'u7-111110#34': 'u7-model',
    'u7-115100#35': 'u7-model', 'u7-109180#33': 'u7-model', 'u7-109180#36': 'u7-model',
    'u7-113100#34': 'u7-measure', 'u7-115100#33': 'u7-measure', 'u7-114100#34': 'u7-measure',
    'u8-106110#3': 'u8-vertex', 'u8-107060#6': 'u8-vertex', 'u8-109060#9': 'u8-vertex', 'u8-109060#27': 'u8-vertex',
    'u8-109110#5': 'u8-vertex', 'u8-109180#8': 'u8-vertex', 'u8-109180#30': 'other',
    'u8-109180#31': 'u8-axial', 'u8-109180#35': 'u8-axial', 'u8-115100#36': 'u8-axial', 'u8-113100#35': 'u8-axial',
    'u8-111110#36': 'u8-aphakia', 'u8-115100#24': 'u8-farpoint',
    'u9-106110#2': 'u9-mech', 'u9-106110#38': 'u9-demand', 'u9-106111#14': 'u9-dof', 'u9-106111#34': 'u9-dof',
    'u9-106111#35': 'u9-dof', 'u9-106111#40': 'u9-amp', 'u9-106111#44': 'u9-dof', 'u9-107060#41': 'u9-amp',
    'u9-108060#35': 'u9-demand', 'u9-109110#41': 'u9-range', 'u9-109180#37': 'u9-demand', 'u9-109180#38': 'u9-presby',
    'u9-109180#39': 'u9-demand', 'u9-109180#40': 'u9-amp', 'u9-109180#43': 'u9-demand', 'u9-109180#45': 'u9-demand',
    'u9-112110#13': 'u9-demand', 'u9-112110#41': 'u9-dof', 'u9-114100#38': 'u9-presby', 'u9-114100#39': 'u9-presby',
    'u9-114100#43': 'u9-dof', 'u9-115100#38': 'u9-mech', 'u9-115100#39': 'u9-demand', 'u9-115100#40': 'u9-range',
    'u9-115100#42': 'u9-amp', 'u9-115100#43': 'u9-mech', 'u9-115100#44': 'u9-mech', 'u9-115100#45': 'u9-dof',
    'u9-115100#46': 'u9-demand',
}
# 本站題依 tags 歸錯時的人工更正（逐題讀過）
OWN_TOPIC = {'physopt-s115b-u8-113-32': 'u7-measure'}   # 超音波測眼軸，屬測量
SAME_IN_FINAL = re.compile(r'本站同題\*\*：(【國考・第(六|七|八|九|十|十一|十二)單元】\d+ 年 驗光師／驗光生|.*physopt-s115[bc])')


def text(x):
    return x if isinstance(x, str) else '\n'.join(map(str, x or []))


def unit_of(set_id):
    m = re.search(r'-(u\d+)b?-|optq', set_id)
    if not m: return None
    return 'u12' if m.group(0) == 'optq' else m.group(1)


def load():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'content', 'bank', 'physopt', '**', '*.json'), recursive=True)):
        d = json.load(open(f, encoding='utf-8')); s = d['set']
        p = s['path'][1] if len(s['path']) > 1 else ''
        if '國考題（期末考範圍）' not in p and '老師抓的' not in p: continue
        ts = '老師抓的' in p
        for q in d['questions']:
            ex = text(q.get('explain'))
            out.append(dict(file=os.path.relpath(f, ROOT).replace('\\', '/'), set=s['id'], setname=s['name'],
                            year=s.get('year') or q.get('year'), ts=ts, q=q, qid=s['id'] + '-' + str(q['n']),
                            dup=bool(ts and SAME_IN_FINAL.search(ex))))
    return out


def classify(items):
    res = {}
    for it in items:
        if it['dup']: continue
        if it['ts']:
            key = it['set'].replace('physopt-teachersite-', '') + '#' + str(it['q']['n'])
            t = TS_TOPIC.get(key)
            if not t: raise SystemExit('老師抓的題沒有人工對照：' + key)
        else:
            tags = set(it['q'].get('tags', []))
            t = next((tid for ks, tid in PRIORITY if tags & ks), None) or FALLBACK.get(unit_of(it['set']))
            t = OWN_TOPIC.get(it['qid'], t)
            if t == 'u7-model' and unit_of(it['set']) == 'u8' and '簡化眼' in tags: t = 'u8-axial'
            if not t: raise SystemExit('沒有考點：' + it['qid'] + ' ' + str(tags))
        res[it['qid']] = t
    return res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--dump')
    a = ap.parse_args()
    items = load(); topic = classify(items)
    cfg = json.load(open(CFG, encoding='utf-8')) if os.path.exists(CFG) else {'topics': []}
    known = {t['id'] for t in cfg['topics']}
    cnt = {}
    for qid, t in topic.items(): cnt.setdefault(t, []).append(qid)
    print('題目總數', len(items), '去重後', len(topic), '老師抓的重複', sum(1 for i in items if i['dup']))
    for t, l in sorted(cnt.items(), key=lambda x: -len(x[1])):
        print(len(l), t, '' if t in known or not known else '（未定義）')
    if a.dump:
        by = {i['qid']: i for i in items}
        json.dump({t: [dict(qid=q, file=by[q]['file'], head=text(by[q]['q']['stem']).split('\n')[0], tags=by[q]['q'].get('tags', []))
                       for q in l] for t, l in cnt.items()}, open(a.dump, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
