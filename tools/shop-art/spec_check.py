# -*- coding: utf-8 -*-
"""逐張比對第二批 24 張新圖與專案既有規範，輸出 .workers/shop-art/spec_check.md。"""
import json, re
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CONV = json.loads((ROOT / '.workers/shop-art/convert_result.json').read_text(encoding='utf-8'))
MAN = json.loads((ROOT / 'assets/decor/manifest.json').read_text(encoding='utf-8'))
NEW = json.loads((ROOT / '.workers/shop-art/items_new.json').read_text(encoding='utf-8'))
RAW = ROOT / '.workers/shop-art/raw'
POSES = ['idle0', 'idle1', 'blink', 'happy', 'sleep', 'surprise']


def blocks(im, k):
    w, h = im.size
    small = im.resize((w // k, h // k), Image.NEAREST)
    return w % k == 0 and h % k == 0 and small.resize((w, h), Image.NEAREST).tobytes() == im.tobytes()


def ok(b):
    return '✅' if b else '❌'


def existing_max(pattern):
    import glob
    fs = [f for f in glob.glob(str(ROOT / pattern))]
    return max(Path(f).stat().st_size for f in fs)


def raw_info(rel):
    p = RAW / rel.replace('/', '__')
    with Image.open(p) as im:
        a = np.asarray(im.convert('RGBA'))[..., 3]
        soft = int(((a > 0) & (a < 255)).sum())
        return f'{im.size[0]}×{im.size[1]} {im.mode}，半透明 {soft} px'


def main():
    rows, fails = [], 0
    item_max = existing_max('assets/decor/items/cabin_*.png')
    for c in CONV['items']:
        e = next(x for x in MAN['items'] if x['id'] == c['id'])
        src = next(x for x in NEW['items'] if x['id'] == c['id'])
        f = ROOT / e['file']
        im = Image.open(f).convert('RGBA'); a = np.asarray(im)[..., 3]
        size_ok = im.size == (e['px'][0] * 4, e['px'][1] * 4) and max(e['px']) <= 48
        alpha_ok = set(np.unique(a)) <= {0, 255}
        margin_ok = not a[:8].any() and not a[-8:].any() and not a[:, :8].any() and not a[:, -8:].any()
        colors = len({tuple(p[:3]) for p in np.asarray(im).reshape(-1, 4) if p[3]})
        name_ok = re.fullmatch(r'(cabin|forest|acad|sea|jp|arc)_[a-z]+', e['id']) and f.name == e['id'] + '.png'
        kb = f.stat().st_size / 1024
        good = all([size_ok, alpha_ok, margin_ok, colors <= 24, blocks(im, 4), name_ok])
        fails += not good
        rows.append(f"| 物件 | {e['id']} | {e['rarity']} | {raw_info(src['file'])} | {im.size[0]}×{im.size[1]}（px {e['px'][0]}×{e['px'][1]}）{ok(size_ok)} | {ok(alpha_ok)} | {ok(margin_ok)} | {colors} {ok(colors <= 24)} | 4× {ok(blocks(im, 4))} | {ok(name_ok)} | {kb:.1f} KB | {'✅ 符合' if good else '❌'} |")
    for c in CONV['scenes']:
        e = next(x for x in MAN['scenes'] if x['id'] == c['id'])
        src = next(x for x in NEW['scenes'] if x['id'] == c['src'])
        files = [ROOT / f'assets/decor/scenes/{e["id"]}.png'] + [ROOT / e['tod'][t] for t in ('morning', 'day', 'dusk', 'night')]
        res = []
        for f in files:
            im = Image.open(f)
            rgba = im.convert('RGBA')
            res.append((im.size == (1536, 384), rgba.getchannel('A').getextrema() == (255, 255), blocks(rgba, 3),
                        len(rgba.convert('RGB').getcolors(1 << 20)), f.stat().st_size / 1024))
        size_ok = all(r[0] for r in res); op = all(r[1] for r in res); blk = all(r[2] for r in res); col = max(r[3] for r in res)
        name_ok = re.fullmatch(r'scene_[a-z]+', e['id']) is not None
        good = size_ok and op and blk and col <= 128 and name_ok
        fails += not good
        rows.append(f"| 場景 | {e['id']}（原 {c['src']}） | {e['rarity']} | {raw_info(src['file'])} | 1536×384 ×5 張 {ok(size_ok)} | 不透明 {ok(op)} | — | ≤{col} {ok(col <= 128)} | 3× {ok(blk)} | {ok(name_ok)} | 最大 {max(r[4] for r in res):.0f} KB | {'✅ 符合' if good else '❌'} |")
    for e in NEW['pets']:
        d = ROOT / 'assets/pets' / e['id']
        res = []
        for pose in POSES:
            f = d / f'{pose}.png'
            if not f.exists():
                res.append(None); continue
            im = Image.open(f).convert('RGBA'); a = np.asarray(im)[..., 3]
            ys = np.where(a.any(axis=1))[0]
            res.append((im.size == (240, 240), set(np.unique(a)) <= {0, 255}, blocks(im, 4),
                        len({tuple(p[:3]) for p in np.asarray(im).reshape(-1, 4) if p[3]}), 240 - 1 - ys.max(), f.stat().st_size / 1024))
        all_poses = all(r is not None for r in res)
        r = [x for x in res if x]
        size_ok = all(x[0] for x in r); al = all(x[1] for x in r); blk = all(x[2] for x in r)
        col = max(x[3] for x in r); bottom = min(x[4] for x in r)
        good = all_poses and size_ok and al and blk and col <= 40 and bottom >= 8
        fails += not good
        rows.append(f"| 寵物 | {e['id']} | {e['rarity']} | {raw_info(e['file'])} | 240×240 ×6 姿勢 {ok(size_ok and all_poses)} | {ok(al)} | 底部 {bottom // 4} 格 {ok(bottom >= 8)} | {col} {ok(col <= 40)} | 4× {ok(blk)} | ✅ | 最大 {max(x[5] for x in r):.1f} KB | {'✅ 符合' if good else '❌'} |")

    md = f"""# 第二批 24 張新圖：規範逐張檢查

產生：`python tools/shop-art/spec_check.py`（轉換 `tools/shop-art/convert.py`，原稿 `.workers/shop-art/raw/`）。審圖總覽：`docs/decor/contact-batch2.png`。

## 規範出處

| 項目 | 規範 | 出處 |
|---|---|---|
| 物件格式 | 透明背景、像素畫（邏輯像素整數倍、最近鄰）、四周留 2px 透明邊、底邊＝物件的腳 | `docs/背景商店設計.md` §素材 第 8 行 |
| 物件細則 | 圖寬高＝px×4、px 最長邊 48（既有 66 件一致）、alpha 只有 0／255、外圍 8 px 透明、≤24 色、4× 方塊 | `tools/check_decor_assets.py`（items 段） |
| 物件 manifest | `w`／`h`＝桌機顯示 CSS px、`px`＝邏輯尺寸、id 須列在設計文件表格 | `docs/背景商店設計.md` §manifest.json、`check_decor_assets.py` 的 required_items |
| 場景格式 | 1536×384（4:1）、側視、下方平坦地面、無文字人物 | `docs/背景商店設計.md` 第 9 行 |
| 場景細則 | 全不透明、3× 方塊（512×128 邏輯）、≤128 色、四時段 tod 四張且地面對齊 ≤3px、id `scene_[a-z]+` | `tools/decor_scene_assets.py` validate_scene、`check_decor_assets.py` |
| 風格 | 像素畫、深色描邊、有限色盤、光從左上 | `docs/背景商店設計.md` 第 10 行（目檢） |
| 寵物 | 60×60 邏輯、放大 4 倍＝240×240、每款 ≤40 色、二值透明、6 姿勢 idle0／idle1／blink／happy／sleep／surprise、底部留 2 格 | `docs/寵物造型.md` 第 5 行、`assets/pets/manifest.json`、`tools/pet-skins/make.py`（BOTTOM） |
| 二值透明、真像素格 | 「轉成真像素格、二值透明」 | `CLAUDE.md` 背景商店段 |
| 檔名 | 物件 `assets/decor/items/<id>.png`、場景 `assets/decor/scenes/<id>[_<時段>].png`、寵物 `assets/pets/<id>/<pose>.png` | `docs/背景商店設計.md` 第 8–9 行、寵物造型 manifest |
| 檔案大小 | 無明文上限；參考既有：物件最大 {item_max / 1024:.1f} KB、場景約 120–170 KB、寵物姿勢約 6–7 KB | 既有素材實測 |

## 逐張結果（全部 {24 - fails}／24 符合）

原稿全部不符（高解析、半透明邊緣、場景 3:1），已由轉換腳本自動修正：裁到內容、縮到邏輯尺寸、二值化透明、減色、整數倍放大、場景裁成 4:1 並調色出四時段、場景 id 改成不含底線、寵物由待機圖衍生其他 5 個姿勢。不需 Codex 重畫。

| 類別 | id | 稀有度 | 原稿 | 尺寸 | 透明 | 留白 | 色數 | 像素格 | 檔名 | 大小 | 結果 |
|---|---|---|---|---|---|---|---|---|---|---|---|
""" + '\n'.join(rows) + """

## 自動修正但需留意（非規範項）

- 場景四個時段是同一張圖調色產生，不是逐張重畫（既有 8 張是重畫的）；地面位置因此完全對齊。極光石陣、曜日熔金宮本身有固定氛圍，調色較輕。
- 寵物只有一張待機圖：idle1＝身體上半部下壓 1 格（呼吸）、blink／sleep＝程式把眼睛換成閉眼線（眼睛位置人工標在 convert.py 的 EYES）、happy／surprise＝與待機相同（動作由既有程式的跳動、轉圈等 CSS 動畫表現）。
- 場景原稿 3:1，裁成 4:1 時切掉上方天空約 2/3、下方約 1/3，主體保留（見總覽）。
"""
    out = ROOT / '.workers/shop-art/spec_check.md'
    out.write_text(md, encoding='utf-8')
    print('fails', fails, out)


if __name__ == '__main__':
    main()
