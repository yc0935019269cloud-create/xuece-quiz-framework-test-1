"""老師國考複習網站「生理光學」題 → 對應到我們的生理光學 u6～u12 → 比對 → 產生「老師抓的」題本。

輸入：data/teacher/site-physio-raw.json（fetch.py 產生）
      --full <site 全 800 題 json>（可選，fetch.py --all 的輸出；只用來判斷「我們有、網站生理光學章沒有」的題是否在網站其他章）
輸出：
  data/teacher/physopt-u6-u12.json         每題：網站原始欄位＋對應單元＋對應依據＋比對結果
  data/teacher/compare.json                比對結果（給報告用）
  content/bank/physopt/teacher-site/*.json 「老師抓的」題本（每單元一本，optIn）
  img/bank/teacher-site/*.png              網站題目內嵌圖
用法：python -X utf8 tools/teacher-bank/build_teacher.py [--full path]
"""
import json, os, re, sys, glob, base64, unicodedata, difflib, collections

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONTENT = os.path.join(ROOT, 'content')
RAW = os.path.join(ROOT, 'data', 'teacher', 'site-physio-raw.json')
OUT_Q = os.path.join(ROOT, 'data', 'teacher', 'physopt-u6-u12.json')
OUT_C = os.path.join(ROOT, 'data', 'teacher', 'compare.json')
BANK_DIR = os.path.join(CONTENT, 'bank', 'physopt', 'teacher-site')
IMG_DIR = os.path.join(ROOT, 'img', 'bank', 'teacher-site')
UNITS = list(range(6, 13))
ZH = {6: '六', 7: '七', 8: '八', 9: '九', 10: '十', 11: '十一', 12: '十二'}
SITE = 'https://mmu-optometry-review.lichungliu.workers.dev/'


def txt(x):
    if isinstance(x, list):
        return '\n'.join(str(i) for i in x)
    return str(x or '')


def norm(s):
    s = unicodedata.normalize('NFKC', txt(s))
    s = re.sub(r'^\s*【[^】]*】', '', s)
    s = re.sub(r'<[^>]+>', '', s)
    s = s.lower()
    s = re.sub(r'[\s　,，。.、:：;；?？!！()（）\[\]「」『』"\'`*_~\-−–—]+', '', s)
    return s


def grams(s, k=3):
    return {s[i:i + k] for i in range(max(1, len(s) - k + 1))}


# ---------------- 我們的題庫 ----------------
def load_ours():
    ours = {}
    set_info = {}
    for f in sorted(glob.glob(os.path.join(CONTENT, 'bank', '**', '*.json'), recursive=True)):
        if os.path.basename(f).startswith('_') or os.path.normpath(BANK_DIR) in os.path.normpath(f):
            continue
        try:
            d = json.load(open(f, encoding='utf8'))
        except Exception:
            continue
        if not isinstance(d, dict) or 'questions' not in d:
            continue
        st = d.get('set') or {}
        sid = st.get('id') or re.sub(r'[^A-Za-z0-9_-]+', '-', os.path.splitext(os.path.basename(f))[0]).strip('-')
        set_info[sid] = {'name': st.get('name') or sid, 'subject': st.get('subject'), 'file': os.path.relpath(f, ROOT).replace('\\', '/'),
                         'path': st.get('path') or [], 'year': st.get('year')}
        for qi, q in enumerate(d['questions']):
            n = q.get('n', qi + 1)
            qid = f'{sid}-{n}'
            ch = q.get('choices') if isinstance(q.get('choices'), list) else []
            ans = q.get('answer')
            if isinstance(ans, int):
                ans = chr(65 + ans)
            stem = txt(q.get('stem'))
            m = re.match(r'\s*【([^】]*)】', stem)
            ours[qid] = {'id': qid, 'set': sid, 'n': n, 'stem': stem, 'prefix': m.group(1) if m else '',
                         'choices': ch, 'answer': ans if isinstance(ans, str) else None, 'type': q.get('type'),
                         'explain': q.get('explain'), 'tags': q.get('tags') or [],
                         'ns': norm(stem), 'nc': [norm(c) for c in ch]}
    return ours, set_info


def unit_banks():
    """u6～u12 各單元自己的 banks（不含 prior）。"""
    ub, uname = {}, {}
    for u in UNITS:
        f = glob.glob(os.path.join(CONTENT, 'learn', 'physopt', f'physopt-u{u}-*.json'))[0]
        d = json.load(open(f, encoding='utf8'))
        ub[u] = list(d.get('banks') or [])
        uname[u] = d.get('unit')
    return ub, uname


def is_exam(o, set_info):
    p = o['prefix']
    path = ' '.join(set_info.get(o['set'], {}).get('path', []))
    if '老師' in p or '老師' in path:
        return False
    return bool(re.search(r'\d{3}', p)) or '國考題' in o['tags']


def exam_kind(o):
    """our exam kind: vo=驗光師視覺光學 / sg=驗光生眼鏡光學概要 / op=視光學 / other"""
    p = o['prefix']
    if '-optq-' in o['set']:
        return 'op'  # 第十二單元補收的《視光學》卷，前綴也寫「師高」
    if '眼鏡光學' in p or '生普' in p or '生特' in p:
        return 'sg'
    if '視光學' in p and '視覺光學' not in p:
        return 'op'
    if '視覺光學' in p or '師高' in p or '師特' in p:
        return 'vo'
    return 'other'


def year_of(o, set_info):
    m = re.search(r'(1[01]\d)', o['prefix'])
    if m:
        return int(m.group(1))
    return set_info.get(o['set'], {}).get('year')


# ---------------- 比對 ----------------
class Matcher:
    def __init__(self, ours):
        self.ours = ours
        self.idx = collections.defaultdict(set)
        for qid, o in ours.items():
            o['nall'] = o['ns'] + ''.join(o['nc'])
            for g in grams(o['nall']):
                self.idx[g].add(qid)

    def candidates(self, ns, top=12):
        cnt = collections.Counter()
        gs = grams(ns)
        for g in gs:
            for qid in self.idx.get(g, ()):
                cnt[qid] += 1
        out = []
        for qid, c in cnt.most_common(top * 3):
            o = self.ours[qid]
            jac = c / (len(gs) + len(grams(o['nall'])) - c)
            out.append((jac, qid))
        out.sort(reverse=True)
        return out[:top]

    def match(self, stem, choices):
        ns = norm(stem)
        nc = [norm(c) for c in choices]
        res = []
        for jac, qid in self.candidates(ns + ''.join(nc)):
            if jac < 0.25:
                continue
            o = self.ours[qid]
            r = difflib.SequenceMatcher(None, ns, o['ns'], autojunk=False).ratio()
            if o['nc'] and nc:
                rc = difflib.SequenceMatcher(None, '|'.join(sorted(nc)), '|'.join(sorted(o['nc'])), autojunk=False).ratio()
            else:
                rc = r
            # 題幹很短（「下列敘述何者正確？」）時主要看選項
            ws = 0.3 if len(ns) < 30 else 0.75
            sc = ws * r + (1 - ws) * rc
            if r < 0.6 or (o['nc'] and nc and rc < 0.45):
                sc = min(sc, 0.79)
            res.append((round(sc, 4), round(r, 4), round(rc, 4), qid))
        res.sort(reverse=True)
        return res


def answer_texts(choices, letters):
    out = []
    for L in letters:
        i = ord(L) - 65
        if 0 <= i < len(choices):
            out.append(norm(choices[i]))
    return out


def compare_answer(site_q, o):
    """回傳 (same: bool|None, detail)。以選項文字比較，避免選項順序不同。"""
    sa = list(site_q['a'])
    if not o['answer'] or o['type'] not in ('single', 'multi'):
        return None, '我們的題目沒有選擇題答案'
    oa = list(o['answer'])
    st = set(answer_texts(site_q['o'], sa))
    ot = set(answer_texts(o['choices'], oa))
    if o['choices'] and st and ot:
        if st == ot:
            return True, ''
        if st & ot and len(sa) > 1:
            return True, '網站列多個給分答案，包含我們的答案'
        # 選項文字對不上時退回比字母
        all_s = set(norm(c) for c in site_q['o'])
        if not (ot <= all_s):
            if set(sa) == set(oa) or (len(sa) > 1 and set(oa) <= set(sa)):
                return True, '選項文字有改寫，字母相同'
            return False, f'網站 {"".join(sa)}／我們 {"".join(oa)}（選項文字有改寫）'
        return False, f'網站 {"".join(sa)}／我們 {"".join(oa)}'
    if set(sa) == set(oa) or (len(sa) > 1 and set(oa) <= set(sa)):
        return True, ''
    return False, f'網站 {"".join(sa)}／我們 {"".join(oa)}'


# ---------------- 單元對應 ----------------
KW = {
    10: r'purkinje|浦肯|kappa|κ角|角κ|kappa角|入射瞳|出射瞳|stiles|crawford|視軸|瞳孔軸|光軸|視線|固視線|主光線',
    11: r'像差|色散|阿貝|abbe|彗差|球面像差|畸變|場曲|像散|zernike|hartmann|紅綠|色像差|夜間近視|波前',
    12: r'繞射|艾里|airy|瑞利判準|rayleigh判準|mtf|調制轉換|psf|點擴散|對比敏感|空間頻率|logmar|mar|snellen|視力|視錐|針孔|c/deg|cpd|週/度|cycles|解析度|鑑別',
    6: r'干涉|薄膜|抗反射|反射率|偏振|偏光|malus|馬呂斯|散射|瑞利散射|同調|狹縫|光程差|相位|波長|頻率|光子|眩光|穿透率',
    9: r'調節|老花|近點|加入度|景深|焦深|明視|hofstetter|近反射|輻輳',
    8: r'近視|遠視|正視|遠點|屈光不正|軸性|屈光性|knapp|納普|矯正|頂點距離|眼軸|散光',
    7: r'模型眼|簡化眼|gullstrand|節點|主點|焦點|屈光力|房水|水晶體|角膜|視網膜|影像大小|像高',
}


def kw_hit(u, s):
    return re.search(KW[u], s) is not None


def map_unit(q, ch, our_unit_hint):
    """回傳 (unit, 依據文字)。"""
    s = unicodedata.normalize('NFKC', q['s'] + ' ' + ' '.join(q['o'])).lower()
    if our_unit_hint:
        u, sid = our_unit_hint
        return u, f'我們題庫同題在第{ZH[u]}單元題本（{sid}）'
    title = CH_TITLE.get(ch, '')
    base = f'網站章「生理光學第 {ch - 8} 章 {title}」'
    if ch in (9, 10):
        if kw_hit(10, s):
            return 10, base + '；題目講瞳孔／眼軸／Purkinje 影像 → 第十單元'
        if ch == 9 and kw_hit(8, s) and not kw_hit(7, s):
            return 8, base + '；題目講屈光狀態 → 第八單元'
        return 7, base + ' → 第七單元（眼球光學系統、模型眼）'
    if ch == 11:
        if kw_hit(9, s) and re.search(r'調節|老花|近點|加入度', s) and not re.search(r'遠點|眼軸|knapp|納普', s):
            return 9, base + '；題目重點是調節／老花 → 第九單元'
        return 8, base + ' → 第八單元（屈光狀態）'
    if ch == 12:
        return 9, base + ' → 第九單元（調節、老花與景深）'
    if ch == 13:
        if re.search(r'景深|焦深|明視', s):
            return 9, base + '；題目講景深／焦深 → 第九單元（焦深、景深與明視範圍）'
        if re.search(r'繞射|艾里|airy|針孔', s):
            return 12, base + '；題目講繞射／針孔 → 第十二單元'
        return 10, base + ' → 第十單元（孔徑與光路）'
    if ch == 14:
        if re.search(r'繞射|艾里|airy|mtf|psf|點擴散|對比敏感|空間頻率', s):
            return 12, base + '；題目講繞射／影像品質 → 第十二單元'
        return 11, base + ' → 第十一單元（眼球像差）'
    if ch == 15:
        if re.search(r'干涉|薄膜|抗反射|反射率|偏振|偏光|malus|馬呂斯|散射|同調|光程差|狹縫(?!.*繞射)', s):
            return 6, base + '；題目講干涉／薄膜／偏振／散射 → 第六單元（物理光學）'
        return 12, base + ' → 第十二單元（影像品質）'
    if ch == 16:
        if re.search(r'對比敏感|mtf|psf|視力|繞射', s):
            return 12, base + '；題目講影像品質 → 第十二單元'
        return 6, base + ' → 第六單元（散射、反射與偏振）'
    return 7, base


CH_TITLE = {}


def main():
    full_path = None
    if '--full' in sys.argv:
        full_path = sys.argv[sys.argv.index('--full') + 1]
    raw = json.load(open(RAW, encoding='utf8'))
    for c in raw['chapters']:
        CH_TITLE[c['n']] = c['title']
    site = raw['questions']
    umap = raw['umap']
    ours, set_info = load_ours()
    ub, uname = unit_banks()
    bank_unit = {sid: u for u, l in ub.items() for sid in l}
    M = Matcher(ours)

    recs = []
    for q in site:
        chs = [n for n in umap.get(q['id'], []) if 9 <= n <= 16]
        ch = chs[0]
        ms = M.match(q['s'], q['o'])
        good = [m for m in ms if m[0] >= 0.80]
        # 年份不同的國考題常是「只換一個詞」的相似題（例：角膜／水晶體），要幾乎一字不差才算同題
        def same_year_ok(m):
            o = ours[m[3]]
            y = year_of(o, set_info) if is_exam(o, set_info) else None
            return y is None or y == q['y'] or (m[1] >= 0.97 and m[2] >= 0.95)
        near_extra = [m for m in good if not same_year_ok(m)]
        good = [m for m in good if same_year_ok(m)]
        near = near_extra + [m for m in ms if 0.55 <= m[0] < 0.80]
        # 主要對應：優先「u6～u12 自己題本的國考題、同年」，其次任一國考題，其次任何題
        def pri(m):
            o = ours[m[3]]
            return (bank_unit.get(o['set']) is not None, is_exam(o, set_info), year_of(o, set_info) == q['y'], m[0])
        good.sort(key=pri, reverse=True)
        primary = good[0] if good else None
        hint = None
        for m in good:
            o = ours[m[3]]
            if bank_unit.get(o['set']) and is_exam(o, set_info):
                hint = (bank_unit[o['set']], o['set'])
                break
        # 老師課堂題題本（physopt-*teacher-uN）＝老師自己把這題放在第 N 單元，最優先
        for m in good:
            tm = re.search(r'teacher-u(\d+)', ours[m[3]]['set'])
            if tm and 6 <= int(tm.group(1)) <= 12:
                hint = (int(tm.group(1)), ours[m[3]]['set'])
                break
        unit, reason = map_unit(q, ch, hint)
        if hint and 'teacher-u' in hint[1]:
            reason = f'老師課堂題第{ZH[hint[0]]}單元用過這題（{hint[1]}）'
        rec = {'site_id': q['id'], 'exam': q['e'], 'year': q['y'], 'n': q['n'], 'site_topic': q['t'],
               'site_chapters': chs, 'stem': q['s'], 'options': q['o'], 'answer': q['a'], 'note': q.get('note'),
               'has_img': bool(q.get('img')), 'unit': unit, 'unit_name': uname[unit], 'unit_reason': reason,
               'matches': [{'id': m[3], 'score': m[0], 'stem_ratio': m[1], 'choice_ratio': m[2],
                            'set': ours[m[3]]['set'], 'set_name': set_info[ours[m[3]]['set']]['name'],
                            'exam': is_exam(ours[m[3]], set_info), 'unit': bank_unit.get(ours[m[3]]['set'])} for m in good[:6]],
               'near': [{'id': m[3], 'score': m[0]} for m in near[:3]]}
        if primary:
            o = ours[primary[3]]
            same, det = compare_answer(q, o)
            rec['primary'] = primary[3]
            rec['answer_same'] = same
            rec['answer_detail'] = det
            rec['content_same'] = primary[1] >= 0.97 and primary[2] >= 0.97
            # 其他對應題的答案也檢查
            rec['other_answer_diff'] = []
            for m in good[1:]:
                s2, d2 = compare_answer(q, ours[m[3]])
                if s2 is False:
                    rec['other_answer_diff'].append({'id': m[3], 'detail': d2})
        recs.append(rec)

    # -------- 我們有、網站生理光學章沒有 --------
    site_full = None
    if full_path:
        fj = json.load(open(full_path, encoding='utf8'))
        site_full = fj.get('questions') or fj.get('VO_QS')
        full_umap = fj.get('umap') or fj.get('UMAP') or {}
        chap_title = {c['n']: c['title'] for c in (fj.get('chapters') or fj.get('UNITS') or [])}
    matched_ours = {m['id'] for r in recs for m in r['matches']}
    ours_only = []
    ours_scope = collections.Counter()
    for u in UNITS:
        for sid in ub[u]:
            for qid, o in ours.items():
                if o['set'] != sid or not is_exam(o, set_info):
                    continue
                k = exam_kind(o)
                ours_scope[(u, k)] += 1
                if k != 'vo' or qid in matched_ours:
                    continue
                item = {'id': qid, 'unit': u, 'prefix': o['prefix'], 'set': sid}
                if site_full is not None:
                    # 網站其他章有沒有？
                    best = None
                    for sq in site_full:
                        if sq['id'] in umap:
                            continue
                        r = difflib.SequenceMatcher(None, o['ns'], norm(sq['s']), autojunk=False).quick_ratio()
                        if r < 0.75:
                            continue
                        r = difflib.SequenceMatcher(None, o['ns'], norm(sq['s']), autojunk=False).ratio()
                        if r >= 0.8 and (best is None or r > best[0]):
                            best = (r, sq)
                    if best:
                        sq = best[1]
                        item['site_other'] = {'site_id': sq['id'], 'exam': sq['e'], 'n': sq['n'],
                                              'chapters': [f'{chap_title.get(n, n)}' for n in full_umap.get(sq['id'], [])]}
                ours_only.append(item)

    json.dump(recs, open(OUT_Q, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    json.dump({'site_total': len(site), 'ours_scope': {f'u{u}-{k}': c for (u, k), c in sorted(ours_scope.items())},
               'ours_only': ours_only, 'full_checked': site_full is not None},
              open(OUT_C, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    write_banks(recs, uname, ours, set_info)
    by_u = collections.Counter(r['unit'] for r in recs)
    print('site physio', len(recs), 'by unit', sorted(by_u.items()))
    print('matched', sum(1 for r in recs if r.get('primary')), 'answer diff', sum(1 for r in recs if r.get('answer_same') is False),
          'unmatched', sum(1 for r in recs if not r.get('primary')), 'ours_only(vo)', len(ours_only))


def save_imgs(q_site, rid):
    out = []
    for k, im in enumerate(q_site_imgs(q_site)):
        m = re.match(r'data:image/(png|jpe?g|gif|webp);base64,(.*)', im, re.S)
        if not m:
            continue
        ext = 'jpg' if m.group(1).startswith('jp') else m.group(1)
        os.makedirs(IMG_DIR, exist_ok=True)
        fn = f'{rid}-{k + 1}.{ext}'
        open(os.path.join(IMG_DIR, fn), 'wb').write(base64.b64decode(m.group(2)))
        out.append(f'img/bank/teacher-site/{fn}')
    return out


SITE_BY_ID = {}


def q_site_imgs(rid):
    im = SITE_BY_ID[rid].get('img') or []
    return im if isinstance(im, list) else [im]


def write_banks(recs, uname, ours, set_info):
    raw = json.load(open(RAW, encoding='utf8'))
    for q in raw['questions']:
        SITE_BY_ID[q['id']] = q
    os.makedirs(BANK_DIR, exist_ok=True)
    for f in glob.glob(os.path.join(BANK_DIR, '*.json')):
        os.remove(f)
    for u in UNITS:
        rs = sorted([r for r in recs if r['unit'] == u], key=lambda r: (r['year'], r['site_id'].split('-')[0], r['n']))
        if not rs:
            continue
        qs = []
        for r in rs:
            imgs = save_imgs(r['site_id'], r['site_id'])
            letters = list(r['answer'])
            ex = [f'**網站答案**：{"、".join(letters)}' + (f'（{r["note"]}）' if r.get('note') else '')]
            ans = letters[0]
            qtype = 'single'
            if len(letters) > 1:
                ex.append(f'網站標示多個選項都給分（{"、".join(letters)}）；本題以 {ans} 判對，選其他給分選項也請視為正確。')
            p = r.get('primary')
            if p:
                o = ours[p]
                where = f'{set_info[o["set"]]["name"]} 第 {o["n"]} 題'
                if r.get('answer_same') is False:
                    ex.append(f'⚠️ **答案不一致**：我們題庫同題（{where}）答案與網站不同（{r["answer_detail"]}）。以考選部公告為準，請見比對報告。')
                else:
                    ex.append(f'**本站同題**：{where}。')
                    oe = o.get('explain')
                    if oe and r.get('answer_same') and r.get('content_same'):
                        ex.append('')
                        ex.append('以下為本站同題的詳解：')
                        ex.append('')
                        ex.extend(oe if isinstance(oe, list) else [oe])
            else:
                ex.append('本站題庫尚未收錄這一題；老師網站沒有附詳解。')
            ex.append('')
            ex.append(f'**出處**：{r["exam"]}驗光師《視覺光學》第 {r["n"]} 題（老師國考複習網站「生理光學第 {r["site_chapters"][0] - 8} 章」）。')
            ex.append(f'**單元對應依據**：{r["unit_reason"]}。')
            stem = r['stem']
            if stem.lstrip().startswith('承上'):
                a, k = r['site_id'].rsplit('-', 1)
                prev = SITE_BY_ID.get(f'{a}-{int(k) - 1}')
                if prev:
                    stem = f'（前一題：{prev["s"]}）\n\n' + stem
            qq = {'n': r['site_id'], 'type': qtype, 'year': r['year'],
                  'stem': f'【老師抓的｜{r["exam"]} 第 {r["n"]} 題】\n\n' + stem,
                  'choices': r['options'], 'answer': ans, 'explain': ex,
                  'tags': ['老師抓的', CH_TITLE.get(r['site_chapters'][0], '')]}
            if imgs:
                qq['img'] = imgs
            qs.append((r['site_id'], r['exam'], int(r['year']), qq))
        write_unit_sets(u, uname[u], qs)


def write_unit_sets(u, uname_u, items):
    """一個單元的題目依「考試」分本，放在年份層底下，和國考題本同結構：
    path＝生理光學／老師抓的（國考複習網站）／<單元>／<N> 年；題本 id＝physopt-teachersite-u<單元>-<考試代碼>，
    題號 n＝該卷題號，所以題目 id（題本 id-n）＝physopt-teachersite-u<單元>-<考試代碼>-<題號>，與 v218 一樣、作答紀錄不斷。
    items：[(site_id '106060-11', 考試名稱 '106年特考', 年份, 題目 dict)]"""
    groups = collections.OrderedDict()
    for site_id, exam, year, qq in items:
        code, num = site_id.rsplit('-', 1)
        q = dict(qq)
        q['n'] = int(num)
        groups.setdefault((year, code), {'exam': exam, 'qs': []})['qs'].append(q)
    idx_in_year = collections.Counter()
    for (year, code) in sorted(groups):
        g = groups[(year, code)]
        g['qs'].sort(key=lambda q: q['n'])
        k = idx_in_year[year]
        idx_in_year[year] += 1
        exam_name = g['exam'].replace('年', ' 年', 1)
        data = {'schema': 'xd-bank/1',
                'set': {'id': f'physopt-teachersite-u{u}-{code}', 'subject': 'physopt',
                        'name': f'【老師抓的・第{ZH[u]}單元】{exam_name}驗光師《視覺光學》',
                        'year': year,
                        'path': ['生理光學', '老師抓的（國考複習網站）', uname_u, f'{year} 年'],
                        'order': 97000 + u * 100 + (year - 100) * 5 + k, 'optIn': True,
                        'source': f'老師的驗光師國考複習網站（{SITE}）「生理光學」章節題目中，{g["exam"]}《視覺光學》依題目主題對應到第{ZH[u]}單元的題目；題幹、選項、答案照網站。網站沒有詳解，有同題時附本站詳解。'},
                'questions': g['qs']}
        json.dump(data, open(os.path.join(BANK_DIR, f'physopt-teachersite-u{u}-{code}.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
