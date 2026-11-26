"""把講義頁面（E:/NEWTEST/oslo_work/pages、pptx 圖）裁切成課程用圖 img/oslo/*.png，畫紅框與步驟編號。
座標一律用「原頁面寬高的百分比」(x0, y0, x1, y1)。個資：intro-24 的最近開啟檔案清單整段裁掉，不進圖。
用法：python tools/oslo-qa/make_figs.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

SRC = 'E:/NEWTEST/oslo_work'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'img', 'oslo')
os.makedirs(OUT, exist_ok=True)
FONT = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 22)

# 名稱: (來源, 裁切框, [(標記框, 編號), ...])  標記框 None = 只放編號在指定點
FIGS = {
    'install-wizard': ('pages/intro-04.png', (0, 0, 100, 88), []),   # y 到 88：去掉右下校徽
    'first-start': ('pptx/image8.png', (0, 0, 100, 100), []),
    'startup-option': ('pages/intro-07.png', (37, 25, 91, 72), [((53, 64, 60, 69), '1'), ((50, 27, 89, 51), '2')]),
    'database': ('pages/intro-08.png', (9, 14, 91, 93), [((9, 32, 44, 60), '1'), ((44, 22, 91, 85), '2')]),
    'tile-windows': ('pages/intro-10.png', (4, 10, 92, 98), [((4, 20, 43, 52), '1'), ((4, 52, 43, 96), '2'), ((43, 20, 92, 94), '3')]),
    'layout': ('pages/intro-11.png', (4, 11, 92, 98), [((4, 20, 43, 54), '1'), ((4, 54, 43, 96), '2'), ((43, 20, 92, 95), '3')]),
    'wavelength': ('pages/intro-14.png', (4, 11, 92, 99), [((14, 30, 28, 99), '1'), ((46, 36, 92, 85), '2')]),
    'file-new': ('pages/intro-16.png', (50, 58, 80, 83), [((55, 62, 76, 79), '1')]),
    'ebr-field': ('pages/intro-17.png', (16, 38, 84, 93), []),
    'surf1-bk7': ('pages/intro-18.png', (2, 31, 98, 86), [((2, 35, 46, 66), '1'), ((46, 31, 98, 86), '2')]),
    'aperture-stop': ('pages/intro-19.png', (5, 41, 95, 93), [((30, 69, 46, 90), '1'), ((47, 41, 95, 93), '2')]),
    'solve-menu': ('pages/intro-20.png', (7, 38, 93, 85), [((64, 44, 93, 78), '2')]),
    'surface-control': ('pages/intro-21.png', (1, 34, 100, 99), [((40, 71, 68, 99), '1'), ((60, 34, 100, 66), '2')]),
    'efl-check': ('pages/intro-23.png', (19, 46, 81, 93), []),
    'save-lens': ('pages/intro-24.png', (13, 27, 43, 58), []),   # y 只到 58：最近檔案清單（63～82，含人名路徑）不進圖
    'drawing-conditions': ('pages/intro-26.png', (2, 32, 98, 80), [((2, 35.5, 20.5, 66), '1'), ((47, 34, 98, 80), '2')]),
    'draw-image-srf': ('pages/intro-27.png', (1, 34, 99, 88), []),
    'gen-error-fn': ('pages/intro-29.png', (3, 28, 99, 99), [((48, 28, 99, 99), '2')]),
    'ocm-table': ('pages/intro-30.png', (58, 27, 89, 97), []),
    'efl-variable': ('pages/intro-31.png', (3, 27, 96, 98), [((3, 29, 49, 92), '1'), ((52, 27, 95, 65), '2'), ((51, 68, 96, 92), '3')]),
    'iterate-efl': ('pages/intro-32.png', (1, 26, 98, 88), []),   # y 到 88：去掉右下校徽
    'iterate-efl-tw': ('pages/intro-32.png', (50, 32, 98, 88), []),
    'efl-variable-zoom': ('pages/intro-31.png', (51, 66, 96, 99), []),
    'cma3-vars-zoom': ('pages/intro-33.png', (52, 66, 94, 93), []),
    'iterate-both-tw': ('pages/intro-35.png', (52, 19, 97, 94), []),
    'slider-zoom': ('pages/intro-37.png', (46, 29, 99, 100), []),
    'surface-control-zoom': ('pages/intro-21.png', (60, 34, 100, 67), []),
    'cma3-setup': ('pages/intro-33.png', (3, 27, 94, 92), [((3, 29, 49, 92), '1'), ((52, 27, 94, 65), '2'), ((52, 68, 94, 92), '3')]),
    'iterate-both': ('pages/intro-35.png', (1, 19, 97, 94), [((1, 29, 50, 94), '1'), ((52, 19, 97, 94), '2')]),
    'slider-wheel': ('pages/intro-37.png', (1, 28, 99, 100), [((1, 64, 45, 98), '1'), ((52, 29, 91, 57), '2'), ((46, 58, 99, 100), '3')]),
    'ray-analysis': ('pages/data-04.png', (2, 19, 53, 93), []),
    'wavefront': ('pages/data-07.png', (2, 19, 53, 93), []),
    'spot': ('pages/data-09.png', (2, 19, 53, 93), []),
    'psf': ('pages/data-11.png', (2, 19, 53, 93), []),
    'mtf-freq': ('pages/data-13.png', (3, 19, 53, 93), []),
    'mtf-focus': ('pages/data-15.png', (3, 19, 53, 93), []),
    'draw-2d3d': ('pages/data-03.png', (1, 20, 98, 88), []),
}


def px(box, W, H):
    return [box[0] * W / 100, box[1] * H / 100, box[2] * W / 100, box[3] * H / 100]


def make(name, src, crop, marks):
    im = Image.open(os.path.join(SRC, src)).convert('RGB')
    W, H = im.size
    c = [round(v) for v in px(crop, W, H)]
    im = im.crop(tuple(c))
    # 放大到最多 1.25 倍、寬不超過 1400（原頁 1200×675）
    k = min(1.25, 1400 / im.width)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(im)
    for box, num in marks:
        b = px(box, W, H)
        b = [(b[0] - c[0]) * k, (b[1] - c[1]) * k, (b[2] - c[0]) * k, (b[3] - c[1]) * k]
        b = [max(3, b[0]), max(3, b[1]), min(im.width - 3, b[2]), min(im.height - 3, b[3])]
        d.rounded_rectangle(b, radius=8, outline=(228, 30, 30), width=5)
        r = 17
        if b[0] - 2 * r - 6 >= 0:            # 紅框左外側
            cx, cy = b[0] - r - 5, b[1] + r + 2
        elif b[1] - 2 * r - 6 >= 0:          # 紅框上外側
            cx, cy = b[0] + r + 2, b[1] - r - 5
        else:                                # 沒空間才放框內左上角
            cx, cy = b[0] + r + 4, b[1] + r + 4
        cx, cy = min(max(cx, r + 2), im.width - r - 2), min(max(cy, r + 2), im.height - r - 2)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(228, 30, 30), outline='white', width=2)
        tw = d.textlength(num, font=FONT)
        d.text((cx - tw / 2, cy - 13), num, fill='white', font=FONT)
    im = im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)   # 截圖顏色少，256 色不失真、檔案小很多
    path = os.path.join(OUT, name + '.png')
    im.save(path, optimize=True)
    return path, im.size


if __name__ == '__main__':
    for n, (s, c, m) in FIGS.items():
        p, sz = make(n, s, c, m)
        print(f'img/oslo/{n}.png', sz, os.path.getsize(p) // 1024, 'KB')
