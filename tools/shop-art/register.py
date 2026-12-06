# -*- coding: utf-8 -*-
"""把第二批 8 件物件、8 個場景寫進 assets/decor/manifest.json（可重跑，已存在就更新）。

先跑 tools/shop-art/convert.py（產生 .workers/shop-art/convert_result.json），
再跑本檔，接著 python tools/decor_text.py && python tools/decor_data.py。
中文名稱與介紹的正本在 tools/decor_text.py。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONV = json.loads((ROOT / '.workers/shop-art/convert_result.json').read_text(encoding='utf-8'))
NEW = json.loads((ROOT / '.workers/shop-art/items_new.json').read_text(encoding='utf-8'))

# 營地動畫：items 的 anim（sway＝底部為軸輕輕搖、sparkle＝稀有閃光、bob＝上下浮動）
ITEM_ANIM = {
    'cabin_spinningwheel': 'sway', 'cabin_cuckooclock': 'sway', 'forest_acornbasket': 'bob', 'acad_abacus': 'bob',
    'sea_driftwoodmobile': 'sway', 'jp_washbasin': 'bob', 'arc_phoenixcage': 'sparkle', 'arc_orrery': 'sparkle',
}
# 場景：可擺放地面帶高度（依轉換後畫面目測）、稀有度、特效層
SCENE_META = {
    'scene_terraces': (0.18, 'N', 'motes'), 'scene_mangrove': (0.16, 'N', 'mist'), 'scene_canyon': (0.16, 'N', 'dust'),
    'scene_mill': (0.18, 'N', 'motes'), 'scene_greenhouse': (0.2, 'N', 'drops'), 'scene_reedlake': (0.14, 'N', 'mist'),
    'scene_aurora': (0.16, 'SR', 'aurora'), 'scene_sunpalace': (0.14, 'SSR', 'sun'),
}


def main():
    p = ROOT / 'assets/decor/manifest.json'
    m = json.loads(p.read_text(encoding='utf-8'))
    src_items = {e['id']: e for e in NEW['items']}
    for c in CONV['items']:
        e = src_items[c['id']]
        entry = {'id': c['id'], 'name': e['name'], 'desc': e['desc'], 'series': e['series'], 'rarity': e['rarity'],
                 'file': e['file'], 'w': c['w'], 'h': c['h'], 'px': c['px'], 'anim': ITEM_ANIM[c['id']], 'batch': 2}
        old = next((i for i, x in enumerate(m['items']) if x['id'] == c['id']), None)
        if old is None:
            # 放在同系列最後面、雜物之前，背包與抽獎顯示順序自然
            last = max(i for i, x in enumerate(m['items']) if x['series'] == e['series'])
            m['items'].insert(last + 1, entry)
        else:
            m['items'][old] = entry
    src_scenes = {e['id']: e for e in NEW['scenes']}
    for c in CONV['scenes']:
        e = src_scenes[c['src']]
        ground, rar, fx = SCENE_META[c['id']]
        entry = {'id': c['id'], 'name': e['name'], 'desc': e['desc'], 'file': c['tod']['day'], 'ground': ground,
                 'night': 'self', 'tod': c['tod'], 'rarity': rar, 'fx': fx, 'batch': 2}
        old = next((i for i, x in enumerate(m['scenes']) if x['id'] == c['id']), None)
        if old is None:
            m['scenes'].append(entry)
        else:
            m['scenes'][old] = entry
    p.write_text(json.dumps(m, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('items', len(m['items']), 'scenes', len(m['scenes']))


if __name__ == '__main__':
    main()
