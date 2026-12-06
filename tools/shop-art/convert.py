# -*- coding: utf-8 -*-
"""把 Codex 產的高解析新圖（.workers/shop-art/raw/）轉成遊戲既有格式。

- 物件：裁到內容、最長邊 44 邏輯像素、外圍留 2 格透明、≤24 色、二值透明、4× 放大（同 check_decor_assets.py）。
- 場景：裁成 4:1、512×128 邏輯像素、≤128 色、3× 放大成 1536×384；另以調色產生早晨／白天／黃昏／夜晚四張
  （地面位置完全相同，validate_scene 的地面對齊檢查可通過）。
- 寵物：60×60 邏輯像素、底部留 2 格、≤32 色、4× 放大成 240×240；只有一張待機圖，
  其他姿勢由程式從待機圖衍生（idle1＝身體往下壓 1 格的呼吸、blink／sleep＝把眼睛換成閉眼線）。
可重跑：python tools/shop-art/convert.py
"""
import json, os, shutil
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / '.workers/shop-art/raw'
NEW = json.loads((ROOT / '.workers/shop-art/items_new.json').read_text(encoding='utf-8'))

# 場景 id 改成不含底線（背景商店設計.md 的檢查規則是 scene_[a-z]+）
SCENE_ID = {
    'scene_rice_terraces': 'scene_terraces', 'scene_mangrove': 'scene_mangrove', 'scene_canyon': 'scene_canyon',
    'scene_mill': 'scene_mill', 'scene_greenhouse': 'scene_greenhouse', 'scene_reedlake': 'scene_reedlake',
    'scene_aurora_ruins': 'scene_aurora', 'scene_sun_palace': 'scene_sunpalace',
}


def stash_raw():
    """第一次執行時把素材資料夾裡的原圖複製到 raw/（之後一律從 raw/ 讀）。"""
    RAW.mkdir(parents=True, exist_ok=True)
    for e in NEW['scenes'] + NEW['items'] + NEW['pets']:
        src = ROOT / e['file']
        dst = RAW / e['file'].replace('/', '__')
        if not dst.exists():
            with Image.open(src) as im:
                if max(im.size) < 1000:
                    raise SystemExit(f'{src} 看起來已經轉換過，raw/ 卻沒有原圖')
            shutil.copy2(src, dst)
    return lambda rel: RAW / rel.replace('/', '__')


def premul_resize(rgba, size):
    a = np.asarray(rgba, dtype=np.float32) / 255
    a[..., :3] *= a[..., 3:4]
    chans = [np.asarray(Image.fromarray((a[..., i] * 255).astype(np.uint8)).resize(size, Image.LANCZOS), np.float32) / 255 for i in range(4)]
    r = np.stack(chans, -1)
    al = r[..., 3:4]
    rgb = np.where(al > 0.01, r[..., :3] / np.maximum(al, 1e-3), 0)
    return np.clip(np.concatenate([rgb, al], -1) * 255, 0, 255).astype(np.uint8)


def keep_main(mask, frac=0.04):
    from scipy import ndimage  # noqa
    lab, n = ndimage.label(mask, structure=np.ones((3, 3)))
    if n <= 1:
        return mask
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    keep = [i + 1 for i, s in enumerate(sizes) if s >= sizes.max() * frac]
    return np.isin(lab, keep)


def quantize(arr, colors):
    opaque = arr[..., 3] > 0
    px = arr[opaque][:, :3]
    pal = Image.fromarray(px.reshape(1, -1, 3)).quantize(colors=colors, method=Image.MEDIANCUT)
    rgb = np.asarray(Image.fromarray(arr[..., :3]).quantize(palette=pal, dither=Image.NONE).convert('RGB'))
    out = np.zeros_like(arr)
    out[..., :3] = rgb
    out[..., 3] = np.where(opaque, 255, 0)
    out[~opaque] = 0
    return out


def sprite(src, max_w, max_h, colors):
    im = Image.open(src).convert('RGBA')
    im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox())
    s = min(max_w / im.width, max_h / im.height)
    w, h = max(1, round(im.width * s)), max(1, round(im.height * s))
    arr = premul_resize(im, (w, h))
    mask = keep_main(arr[..., 3] > 128)
    arr[..., 3] = np.where(mask, 255, 0)
    arr = quantize(arr, colors)
    ys, xs = np.where(arr[..., 3] > 0)
    return arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# ---------------- 物件 ----------------
ITEM_H = {  # 營地顯示高度（CSS px），依實物大小與稀有度，參考既有同級物件
    'cabin_spinningwheel': 48, 'cabin_cuckooclock': 46, 'forest_acornbasket': 30, 'acad_abacus': 46,
    'sea_driftwoodmobile': 52, 'jp_washbasin': 40, 'arc_phoenixcage': 74, 'arc_orrery': 96,
}


def do_items(raw):
    out = []
    for e in NEW['items']:
        a = sprite(raw(e['file']), 44, 44, 24)
        h, w = a.shape[:2]
        canvas = np.zeros((h + 4, w + 4, 4), np.uint8)
        canvas[2:2 + h, 2:2 + w] = a
        Image.fromarray(canvas).resize(((w + 4) * 4, (h + 4) * 4), Image.NEAREST).save(ROOT / e['file'], optimize=True)
        ch = ITEM_H[e['id']]
        out.append({'id': e['id'], 'px': [w + 4, h + 4], 'w': round(ch * (w + 4) / (h + 4)), 'h': ch})
    return out


# ---------------- 場景 ----------------
def grade(rgb, tod, themed):
    x = rgb.astype(np.float32) / 255
    lum = x @ np.array([0.299, 0.587, 0.114], np.float32)
    k = 0.45 if themed else 1.0  # 本身就有固定時段氛圍的場景（極光夜、熔金黃昏）調色較輕
    if tod == 'morning':
        tint = np.array([1.04, 1.0, 1.06]); x = x * (1 - 0.10 * k) + 0.10 * k * np.array([1.0, 0.86, 0.80])
        x = x * (1 + (tint - 1) * k)
    elif tod == 'dusk':
        x = x * (1 + (np.array([1.10, 0.86, 0.70]) - 1) * k) + 0.06 * k * np.array([0.9, 0.35, 0.2])
        x = x * (1 - 0.12 * k)
    elif tod == 'night':
        g = lum[..., None]
        night = (x * 0.35 + g * 0.25) * np.array([0.55, 0.65, 1.05]) + np.array([0.02, 0.03, 0.08])
        x = x * (1 - k) + night * k
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)


def do_scenes(raw):
    out = []
    for e in NEW['scenes']:
        sid = SCENE_ID[e['id']]
        im = Image.open(raw(e['file'])).convert('RGB')
        w = im.width; h = w // 4
        top = (im.height - h) * 2 // 3  # 多裁天空、少裁地面
        im = im.crop((0, top, w, top + h))
        small = im.resize((512, 128), Image.LANCZOS)
        themed = sid in ('scene_aurora', 'scene_sunpalace')
        files = {}
        base = None
        for tod in ('base', 'morning', 'day', 'dusk', 'night'):
            arr = np.asarray(small) if tod in ('base', 'day') else grade(np.asarray(small), tod, themed)
            q = Image.fromarray(arr).quantize(colors=128, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')
            big = q.resize((1536, 384), Image.NEAREST)
            name = f'{sid}.png' if tod == 'base' else f'{sid}_{tod}.png'
            big.save(ROOT / 'assets/decor/scenes' / name, optimize=True)
            if tod != 'base':
                files[tod] = f'assets/decor/scenes/{name}'
        old = ROOT / e['file']
        if old.name != f'{sid}.png' and old.exists():
            old.unlink()  # 原圖已在 raw/
        out.append({'id': sid, 'src': e['id'], 'tod': files})
    return out


# ---------------- 寵物 ----------------
L, SCALE, BOTTOM = 60, 4, 2


# 每隻寵物兩眼的大約中心（60×60 邏輯座標，看放大格線圖人工標的）
EYES = {
    'quokka': [(29, 21), (38, 21)], 'capybara': [(26, 26), (45, 23)], 'axolotl': [(12, 37), (25, 38)],
    'hedgehog': [(32, 27), (46, 26)], 'red_panda': [(13, 29), (25, 30)], 'penguin': [(27, 27), (41, 26)],
    'jade_kirin': [(36, 27), (47, 27)], 'solar_phoenix': [(14, 29), (24, 30)],
}


def find_eyes(f, pid):
    """從人工標的中心往外找：暗色瞳孔＋夾在裡面的白色亮點＝一隻眼睛。"""
    lum = f[..., :3].astype(int) @ np.array([299, 587, 114]) // 1000
    op = f[..., 3] > 0
    eyes = []
    for cx, cy in EYES[pid]:
        ys, xs = [], []
        dark = [(y, x) for y in range(cy - 3, cy + 4) for x in range(cx - 3, cx + 4)
                if 0 <= y < L and 0 <= x < L and op[y, x] and lum[y, x] < 105]
        if not dark:
            continue
        dy = [d[0] for d in dark]; dx = [d[1] for d in dark]
        y0, y1, x0, x1 = min(dy), max(dy), min(dx), max(dx)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if op[y, x] and (lum[y, x] < 105 or lum[y, x] > 200):
                    ys.append(y); xs.append(x)
        eyes.append((np.array(ys), np.array(xs)))
    return eyes


def close_eyes(f, eyes):
    g = f.copy()
    lum = f[..., :3].astype(int) @ np.array([299, 587, 114]) // 1000
    for ys, xs in eyes:
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        k = int(np.argmin(lum[ys, xs])); line = f[ys[k], xs[k], :3]
        ring = []
        for y in range(y0 - 1, y1 + 2):
            for x in range(x0 - 1, x1 + 2):
                if (y < y0 or y > y1 or x < x0 or x > x1) and 0 <= y < L and 0 <= x < L and f[y, x, 3] and 90 <= lum[y, x] <= 235:
                    ring.append(tuple(f[y, x, :3]))
        fill = max(set(ring), key=ring.count) if ring else (200, 160, 120)
        for y, x in zip(ys, xs):
            g[y, x, :3] = fill
        yl = (y0 + y1 + 1) // 2
        for x in range(x0, x1 + 1):
            if g[yl, x, 3]:
                g[yl, x, :3] = line
        # 閉眼線兩端往下彎一格，看起來是「^」的笑眼／閉眼
        for x in (x0, x1):
            if yl + 1 < L and g[yl + 1, x, 3] and x1 - x0 >= 3:
                g[yl, x, :3] = fill; g[yl + 1, x, :3] = line
    return g


def breathe(f):
    """idle1：腳不動，身體上半部往下壓 1 格（最上排移除）。"""
    ys, xs = np.where(f[..., 3] > 0)
    top, bot = ys.min(), ys.max()
    cut = top + (bot - top) * 2 // 3
    g = f.copy()
    g[top + 1:cut + 1] = f[top:cut]
    g[top] = 0
    return g


def do_pets(raw):
    out = []
    for e in NEW['pets']:
        a = sprite(raw(e['file']), L - 6, L - BOTTOM - 6, 32)
        h, w = a.shape[:2]
        f = np.zeros((L, L, 4), np.uint8)
        top = L - BOTTOM - h; left = (L - w) // 2
        f[top:top + h, left:left + w] = a
        eyes = find_eyes(f, e['id'])
        closed = close_eyes(f, eyes) if eyes else f
        poses = {'idle0': f, 'idle1': breathe(f), 'blink': closed, 'happy': f, 'sleep': breathe(closed), 'surprise': f}
        d = ROOT / 'assets/pets' / e['id']
        for name, img in poses.items():
            Image.fromarray(img).resize((L * SCALE, L * SCALE), Image.NEAREST).save(d / f'{name}.png', optimize=True)
        out.append({'id': e['id'], 'eyes': len(eyes)})
    return out


def contact(items, scenes, pets):
    """審圖總覽：docs/decor/contact-batch2.png"""
    cells = []
    for s in scenes:
        cells.append(('scene', [Image.open(ROOT / s['tod'][t]) for t in ('morning', 'day', 'dusk', 'night')]))
    W = 1560
    rows = []
    for _, ims in cells:
        row = Image.new('RGBA', (W, 100), (20, 20, 28, 255))
        for i, im in enumerate(ims):
            row.paste(im.resize((384, 96), Image.NEAREST), (4 + i * 388, 2))
        rows.append(row)
    row = Image.new('RGBA', (W, 220), (20, 20, 28, 255)); x = 4
    for it in items:
        im = Image.open(ROOT / f"assets/decor/items/{it['id']}.png").convert('RGBA')
        s = 200 / max(im.size); im = im.resize((round(im.width * s), round(im.height * s)), Image.NEAREST)
        row.paste(im, (x, 216 - im.height), im); x += im.width + 8
    rows.append(row)
    for e in pets:
        pass
    row = Image.new('RGBA', (W, 130), (20, 20, 28, 255)); x = 4
    for p in pets:
        for pose in ('idle0', 'idle1', 'blink'):
            im = Image.open(ROOT / f"assets/pets/{p['id']}/{pose}.png").convert('RGBA').resize((60, 60), Image.NEAREST)
            row.paste(im.resize((60, 60)), (x, 4 if pose != 'blink' else 66) if False else (x, 4), im)
            x += 62 if pose != 'blink' else 72
        if x > W - 200:
            rows.append(row); row = Image.new('RGBA', (W, 130), (20, 20, 28, 255)); x = 4
    rows.append(row)
    sheet = Image.new('RGBA', (W, sum(r.height for r in rows)))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y)); y += r.height
    (ROOT / 'docs/decor').mkdir(parents=True, exist_ok=True)
    sheet.save(ROOT / 'docs/decor/contact-batch2.png')


def main():
    raw = stash_raw()
    items = do_items(raw); scenes = do_scenes(raw); pets = do_pets(raw)
    contact(items, scenes, pets)
    res = {'items': items, 'scenes': scenes, 'pets': pets}
    (ROOT / '.workers/shop-art/convert_result.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(res, ensure_ascii=False))


if __name__ == '__main__':
    main()
