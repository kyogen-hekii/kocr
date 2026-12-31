#!/usr/bin/env python3
"""図切り出しの監査修正（2026-12-29 全84枚目視監査の結果）
- RECROP: 台帳bboxが外していた4枚をページ画像から取り直し
- TRIM: 本文行の混入・隣図の混入を除去
- PAINT: 余白上の文字断片を白で消す（#21）
"""
from pathlib import Path
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent
FIG = BASE / 'book' / '13歳から鍛える具体と抽象' / 'figures'

RECROP = {  # filename: (page, [x0,y0,x1,y1] in 1000x1000)
    '01_添付図_6_③「具体化」と「抽象化」.png': (13, [95, 100, 890, 600]),
    '03_添付図_16_抽象の視点と具体の視点.png': (59, [10, 375, 985, 985]),
    '03_添付図_17_ジャンルと例の関係.png': (61, [100, 440, 885, 775]),
    '06_添付図_2_コミュニケーションの抽象と具体.png': (155, [30, 25, 915, 360]),
}
TRIM = {  # filename: (top, bottom, left) px
    '00_添付図_2_タイトルページのイラスト.png': (0, 20, 0),
    '03_添付図_12_「燃えるゴミ」「燃えないゴミ」への分類図.png': (0, 0, 0),  # paint only
    '03_添付図_15_抽象化とは？.png': (14, 0, 0),
    '03_添付図_18_具体と抽象の高層ピラミッド.png': (0, 36, 0),
    '03_添付図_23_具体と抽象の関係.png': (78, 0, 0),
    '04_添付図_2_具体的経験から一般的法則を導く.png': (68, 0, 0),
    '04_添付図_3_一般的法則から具体的指針を導く.png': (52, 0, 0),
    '04_添付図_15_「具体化」と「抽象化」の関連図.png': (44, 0, 0),
    '05_添付図_13_ことわざの成り立ち.png': (70, 0, 0),
    '05_添付図_16_抽象的な絵画.png': (0, 0, 12),
    '06_添付図_12_「教室を片づける」のピラミッド構造.png': (16, 0, 0),
    '06_添付図_13_「空腹を満たす」の具体と抽象.png': (24, 0, 0),
}
PAINT = {  # filename: [(x0,y0,x1,y1), ...] white-out on the crop
    '03_添付図_12_「燃えるゴミ」「燃えないゴミ」への分類図.png': [(180, 0, 250, 30)],
}

for fname, (page, box) in RECROP.items():
    img = Image.open(BASE / 'pages' / f'{page:03d}.png')
    W, H = img.size
    x0, y0, x1, y1 = box
    img.crop((int(x0 / 1000 * W), int(y0 / 1000 * H),
              int(x1 / 1000 * W), int(y1 / 1000 * H))).save(FIG / fname)
    print('recrop', fname)
for fname, (t, b, l) in TRIM.items():
    if (t, b, l) == (0, 0, 0):
        continue
    p = FIG / fname
    im = Image.open(p)
    im.crop((l, t, im.width, im.height - b)).save(p)
    print('trim', fname, (t, b, l))
for fname, rects in PAINT.items():
    p = FIG / fname
    im = Image.open(p)
    d = ImageDraw.Draw(im)
    for r in rects:
        d.rectangle(r, fill='white')
    im.save(p)
    print('paint', fname)
print('done')
