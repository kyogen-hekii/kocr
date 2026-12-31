#!/usr/bin/env python3
"""『13歳から鍛える 具体と抽象』組立 v2
- 章・節単位でファイル分割（スワイプQ4却下を受けて再分割）
- p.89のチャートを図としても追加（Q3却下）
- 図枠の手修正（p.63, p.188, トリム2件）を台帳上書きとして保持
"""
import glob, re, json, shutil, unicodedata
from pathlib import Path
from PIL import Image

BASE = Path(__file__).resolve().parent
BOOK = BASE / 'book' / '13歳から鍛える具体と抽象'
CHUNKS = ['001-015','016-030','031-045','046-060','061-075','076-090','091-105',
          '106-120','121-135','136-150','151-165','166-180','181-195','196-207']

if BOOK.exists():
    shutil.rmtree(BOOK)

# ---- 1. ブロック列 ----
blocks = []
for c in CHUNKS:
    for b in (BASE / 'frag' / f'{c}.txt').read_text().split('\n\n'):
        b = b.strip()
        if b:
            blocks.append((c, b))
N0 = len(blocks)

# ---- 2. 段落結合（検証済みリスト） ----
EXCLUDE = {0,6,10,14,40,59,73,77,102,167,175,182,253,260,263,289,296,319,334,399,
           457,468,500,555,584,616,650,683,714,733,739,757,767,797,908,1073,1153,1160,1215}
PLAN = [0,6,10,14,40,43,59,73,77,86,102,167,175,176,182,185,213,220,235,253,254,257,260,
        263,279,289,291,296,301,319,334,342,357,373,379,399,422,439,446,457,468,469,475,
        500,508,518,534,540,553,555,562,567,574,584,609,616,618,648,650,670,683,692,695,
        714,717,724,727,733,734,739,755,757,767,797,803,832,845,875,908,936,1000,1013,
        1015,1032,1042,1046,1048,1070,1073,1099,1128,1153,1160,1163,1172,1174,1211,1215]
NEWLINE = {257,279,373,508,518,534,692,727,1013,1042,1046,1048,1172,1174,820}
joins = {i: ('newline' if i in NEWLINE else 'direct') for i in PLAN if i not in EXCLUDE}
joins[820] = 'newline'
joins[826] = 'direct'

merged = []
i = 0
while i < len(blocks):
    c, t = blocks[i]
    while i in joins and i + 1 < len(blocks):
        sep = '\n' if joins[i] == 'newline' else ''
        t = t + sep + blocks[i + 1][1]
        i += 1
    merged.append((c, t))
    i += 1
print(f'blocks: {N0} -> {len(merged)} after {len(joins)} joins')

# ---- 3. ・項目の同ブロック化 ----
def heading_like(t):
    return len(t) <= 40 and '\n' not in t and not t.endswith(('。','、','：',':'))
out = []
for c, t in merged:
    if t.startswith('・') and out:
        pc, pt = out[-1]
        if not pt.startswith('〔') and not heading_like(pt):
            out[-1] = (pc, pt + '\n' + t)
            continue
    out.append((c, t))
merged = out
print(f'blocks after list-merge: {len(merged)}')

# ---- 4. p.89 チャートの図マーカー挿入（表ブロックの直前） ----
P89_MARKER = ('〔添付図 4WとWhy／Howの違い〕When・Where・Who・Whatの4Wと、Why・Howを対比した図。'
              '4Wは知識の疑問詞で「点」、Why・Howは思考の疑問詞で「線」とされ、穴埋め問題の難易やAIによる代替のしやすさが対比されている。')
texts = [t for _, t in merged]
for j, t in enumerate(texts):
    if t.startswith('〔表 4WとWhy'):
        texts.insert(j, P89_MARKER)
        print(f'p89 figure marker inserted before block {j}')
        break
else:
    raise SystemExit('p89 table block not found')

# ---- 5. 章・節分割 ----
def find_block(pred, start=0):
    for j in range(start, len(texts)):
        if pred(texts[j]):
            return j
    raise ValueError('block not found')

i_hajime = find_block(lambda t: t == 'はじめに')
i_toc    = find_block(lambda t: '13歳から鍛える具体と抽象' in t and t.endswith('目次'), i_hajime)
i_ch1 = find_block(lambda t: t.startswith('第1章 '), i_toc)
i_ch2 = find_block(lambda t: t.startswith('第2章 '), i_ch1)
i_ch3 = find_block(lambda t: t.startswith('第3章 '), i_ch2)
i_ch4 = find_block(lambda t: t.startswith('第4章 '), i_ch3)
i_ch5 = find_block(lambda t: t.startswith('第5章 '), i_ch4)
i_matome = find_block(lambda t: t == '具体と抽象の違いのまとめ', i_ch5)
i_owa    = find_block(lambda t: t.startswith('おわりに'), i_matome)
i_author = find_block(lambda t: t == '【著者紹介】', i_owa)
i_colo   = find_block(lambda t: t == '13歳から鍛える具体と抽象', i_author)
parts = [
    ('00_表紙.txt',           texts[:i_hajime]),
    ('01_はじめに.txt',       texts[i_hajime:i_toc]),
    ('02_目次.txt',           texts[i_toc:i_ch1]),
    ('03_第1章.txt',          texts[i_ch1:i_ch2]),
    ('04_第2章.txt',          texts[i_ch2:i_ch3]),
    ('05_第3章.txt',          texts[i_ch3:i_ch4]),
    ('06_第4章.txt',          texts[i_ch4:i_ch5]),
    ('07_第5章.txt',          texts[i_ch5:i_matome]),
    ('08_まとめと確認問題.txt', texts[i_matome:i_owa]),
    ('09_おわりに.txt',       texts[i_owa:i_author]),
    ('10_著者紹介.txt',       texts[i_author:i_colo]),
    ('11_奥付.txt',           texts[i_colo:]),
]
for name, ts in parts:
    print(name, len(ts), 'blocks | first:', ts[0][:30])

# ---- 6. 図台帳との対応付け ----
fig_entries = []
for f in sorted(glob.glob(str(BASE / 'figs-json' / '*.jsonl'))):
    for line in open(f):
        d = json.loads(line)
        if 'bbox' in d:
            fig_entries.append(d)
fig_entries.sort(key=lambda d: (d['page'], d['idx']))
print('figure entries:', len(fig_entries))

markers = []
FIGRE = re.compile(r'^〔\s*添付図\s*(.*?)〕')
for name, ts in parts:
    for j, t in enumerate(ts):
        m = FIGRE.match(t)
        if m:
            markers.append((name, j, m.group(1).strip()))
print('markers in text:', len(markers))
assert len(markers) == len(fig_entries), 'marker/entry count mismatch'

def compact(s):
    return ''.join(ch for ch in unicodedata.normalize('NFKC', s) if ch.isalnum())
bad = 0
for (name, j, cap), e in zip(markers, fig_entries):
    if compact(cap) != compact(e['caption']):
        bad += 1
        print(f'  caption differs: p{e["page"]} text={cap!r} ledger={e["caption"]!r}')
print('caption mismatches:', bad)

# ---- 7. 切り出し（手修正の上書き付き） ----
BBOX_OVERRIDE = {(63, 1): [30, 15, 950, 862],
                 (188, 1): [140, 20, 820, 510],
                 (188, 2): [110, 565, 880, 995]}
def trims_for(caption):
    if '「野菜」の例' in caption:
        return (45, 0)
    if '生物の分類' in caption:
        return (0, 42)
    return (0, 0)

for sub in ('original', 'figures', 'book', 'notes', 'cards', 'exports'):
    (BOOK / sub).mkdir(parents=True, exist_ok=True)
serial = {}
crop_index = []  # (filename, page, caption) for audit sheets
for (name, j, cap), e in zip(markers, fig_entries):
    prefix = name.split('_', 1)[0]
    serial[prefix] = serial.get(prefix, 0) + 1
    safe_cap = re.sub(r'[\s/\\:*?"<>|]+', '', cap)
    fname = f'{prefix}_添付図_{serial[prefix]}_{safe_cap}.png'
    img = Image.open(BASE / 'pages' / f'{e["page"]:03d}.png')
    W, H = img.size
    x0, y0, x1, y1 = BBOX_OVERRIDE.get((e['page'], e['idx']), e['bbox'])
    px0 = max(0, int(x0 / 1000 * W) - 8); py0 = max(0, int(y0 / 1000 * H) - 8)
    px1 = min(W, int(x1 / 1000 * W) + 8); py1 = min(H, int(y1 / 1000 * H) + 8)
    crop = img.crop((px0, py0, px1, py1))
    tt, tb = trims_for(e['caption'])
    if tt or tb:
        crop = crop.crop((0, tt, crop.width, crop.height - tb))
    crop.save(BOOK / 'figures' / fname)
    crop_index.append((fname, e['page'], cap))
print('figures written:', sum(serial.values()))
(BASE / 'crop_index.json').write_text(json.dumps(crop_index, ensure_ascii=False, indent=1))

# ---- 8. original 書き出し ----
for name, ts in parts:
    (BOOK / 'original' / name).write_text('\n\n'.join(ts) + '\n', encoding='utf-8')
print('original txt written to', BOOK)
