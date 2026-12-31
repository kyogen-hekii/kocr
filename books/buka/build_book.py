#!/usr/bin/env python3
"""『部下としてのAI』組立（2026-12-30、sekai/build_book.py 方式）
- チャンク境界17継ぎ目を目視判定: 直接結合5件
  (046-060 ワークス|ペース、061-075 ク|ローン、151-165 向いてい|る、
   226-240 そのもの|も変更、241-255 MC|P)。改行結合なし。
  図マーカーが境界にあるのは 031-045・106-120（前チャンク末尾が図）、
  136-150・181-195（次チャンク先頭が図）で、いずれも結合なし。
- 図35件はコンタクトシート(audit/sheet1-4.png)で全件目視監査し、
  24件のbboxを修正（BBOX_OVERRIDE、audit/fix1-3.pngで再確認済み）。
  修正内容: 表紙の黒帯除去(p1)、QR・章扉・図の切れ拡張
  (p18,19,54,58,95,105,130,155,181,188,203,208,217,224,257)、
  キャプション半切れの取込み(p28,49)、余白・キャプション断片の除去
  (p39,58,145,188)、章題縦書き文字の混入除去(p172,197,224)、
  マインドマップ上端行の取込み(p143,145)、洗濯機の切れ拡張(p197)。
  p1表紙下部の「文藝春秋」半切れはページ画像自体の切れのためそのまま。
- あとがき見出しは第7章末尾ブロック末尾に「\\nあとがき」と埋まっているため分割。
- 目次パート(02)には目次後のQRダウンロードページ(p18)を含む。
- p.253あとがき謝辞の欧文人名区切りは「、」統一済み（転記時の既知事項、そのまま）。
"""
import re, json, shutil, sys, unicodedata
from pathlib import Path
from PIL import Image

BASE = Path(__file__).resolve().parent
BOOK = BASE / 'book' / '部下としてのAI'
CHUNKS = ['001-015','016-030','031-045','046-060','061-075','076-090','091-105','106-120',
          '121-135','136-150','151-165','166-180','181-195','196-210','211-225','226-240',
          '241-255','256-258']
# 継ぎ目結合: 次チャンクの先頭ブロックを前チャンク末尾ブロックへ結合
SEAM_DIRECT = {'046-060', '061-075', '151-165', '226-240', '241-255'}
SEAM_NEWLINE = set()
DROP_LEDGER = set()
# 監査修正bbox（page: [x0,y0,x1,y1] in 1000x1000）。全図idx=1。
BBOX_OVERRIDE = {
    1: [16, 0, 966, 1000], 18: [395, 290, 585, 450], 19: [350, 595, 775, 895],
    28: [105, 255, 865, 730], 39: [115, 250, 875, 735], 49: [90, 265, 915, 720],
    54: [410, 505, 890, 905], 58: [85, 280, 865, 720], 95: [160, 255, 815, 640],
    105: [215, 230, 745, 675], 110: [110, 35, 885, 950], 130: [310, 585, 770, 895],
    143: [90, 30, 900, 885], 145: [55, 42, 940, 560], 155: [130, 235, 850, 665],
    172: [230, 540, 770, 890], 181: [105, 245, 865, 670], 188: [80, 240, 870, 678],
    197: [340, 440, 765, 890], 203: [110, 240, 870, 675], 208: [90, 270, 865, 655],
    217: [90, 255, 870, 675], 224: [305, 415, 775, 905], 257: [872, 18, 955, 84],
}

if BOOK.exists():
    shutil.rmtree(BOOK)

# ---- 1. ブロック列（継ぎ目結合つき） ----
blocks = []
for c in CHUNKS:
    cb = [b.strip() for b in (BASE / 'frag' / f'{c}.txt').read_text(encoding='utf-8').split('\n\n') if b.strip()]
    if blocks and cb:
        if c in SEAM_DIRECT:
            blocks[-1] = blocks[-1] + cb[0]; cb = cb[1:]
        elif c in SEAM_NEWLINE:
            blocks[-1] = blocks[-1] + '\n' + cb[0]; cb = cb[1:]
    blocks.extend(cb)
print('blocks:', len(blocks))

# ---- 2. ・項目の同ブロック化（gutai方式） ----
def heading_like(t):
    return len(t) <= 40 and '\n' not in t and not t.endswith(('。', '、', '：', ':'))
out = []
for t in blocks:
    if t.startswith('・') and out:
        pt = out[-1]
        if not pt.startswith('〔') and not heading_like(pt):
            out[-1] = pt + '\n' + t
            continue
    out.append(t)
blocks = out
print('blocks after list-merge:', len(blocks))

# ---- 3. あとがき見出しの分割（末尾埋込み） ----
split_at = [j for j, t in enumerate(blocks) if t.endswith('\nあとがき')]
assert len(split_at) == 1, split_at
j = split_at[0]
blocks[j:j + 1] = [blocks[j][:-len('\nあとがき')], 'あとがき']
print('あとがき heading split at block', j)

texts = blocks

# ---- 4. 章・部分割（ランドマーク検索） ----
def find_block(pred, start=0):
    for j in range(start, len(texts)):
        if pred(texts[j]):
            return j
    raise ValueError('block not found')

i_hajime = find_block(lambda t: t.startswith('はじめに'))
i_toc    = find_block(lambda t: t == '目次', i_hajime)
i_ch1 = find_block(lambda t: t == '第1章', i_toc)
i_ch2 = find_block(lambda t: t == '第2章', i_ch1)
i_ch3 = find_block(lambda t: t.startswith('第3章'), i_ch2)
i_ch4 = find_block(lambda t: t == '第4章', i_ch3)
i_ch5 = find_block(lambda t: t.startswith('第5章'), i_ch4)
i_ch6 = find_block(lambda t: t.startswith('第6章'), i_ch5)
i_ch7 = find_block(lambda t: t.startswith('第7章'), i_ch6)
i_ato  = find_block(lambda t: t == 'あとがき', i_ch7)
i_auth = find_block(lambda t: t.startswith('1971年'), i_ato) - 1
i_colo = find_block(lambda t: t == 'イラスト・docco', i_auth)
parts = [
    ('00_表紙.txt',       texts[:i_hajime]),
    ('01_はじめに.txt',   texts[i_hajime:i_toc]),
    ('02_目次.txt',       texts[i_toc:i_ch1]),
    ('03_第1章.txt',      texts[i_ch1:i_ch2]),
    ('04_第2章.txt',      texts[i_ch2:i_ch3]),
    ('05_第3章.txt',      texts[i_ch3:i_ch4]),
    ('06_第4章.txt',      texts[i_ch4:i_ch5]),
    ('07_第5章.txt',      texts[i_ch5:i_ch6]),
    ('08_第6章.txt',      texts[i_ch6:i_ch7]),
    ('09_第7章.txt',      texts[i_ch7:i_ato]),
    ('10_あとがき.txt',   texts[i_ato:i_auth]),
    ('11_著者紹介.txt',   texts[i_auth:i_colo]),
    ('12_奥付.txt',       texts[i_colo:]),
]
for name, ts in parts:
    assert ts, name
    print(name, len(ts), 'blocks | first:', ts[0][:30].replace('\n', ' '))

# ---- 5. 図台帳との対応付け ----
sys.path.insert(0, str(BASE.parent))
from parse_figs import load_entries
fig_entries = [e for e in load_entries(str(BASE)) if (e['page'], e['idx']) not in DROP_LEDGER]
print('figure entries (after drops):', len(fig_entries))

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

# ---- 6. 切り出し（監査修正bbox適用、crops/ 再生成） ----
(BASE / 'crops').mkdir(exist_ok=True)
for sub in ('original', 'figures', 'book', 'notes', 'cards', 'exports'):
    (BOOK / sub).mkdir(parents=True, exist_ok=True)
serial = {}
crop_index = []
for (name, j, cap), e in zip(markers, fig_entries):
    prefix = name.split('_', 1)[0]
    serial[prefix] = serial.get(prefix, 0) + 1
    safe_cap = re.sub(r'[\s/\\:*?"<>|]+', '', cap)
    fname = f'{prefix}_添付図_{serial[prefix]}_{safe_cap}.png'
    img = Image.open(BASE / 'pages' / f'{e["page"]:03d}.png')
    W, H = img.size
    x0, y0, x1, y1 = BBOX_OVERRIDE.get(e['page'], e['bbox'])
    crop = img.crop((int(x0 / 1000 * W), int(y0 / 1000 * H),
                     int(x1 / 1000 * W), int(y1 / 1000 * H)))
    crop.save(BASE / 'crops' / f'p{e["page"]:03d}_{e["idx"]}.png')
    crop.save(BOOK / 'figures' / fname)
    crop_index.append((fname, e['page'], cap))
print('figures written:', sum(serial.values()))
(BASE / 'crop_index.json').write_text(json.dumps(crop_index, ensure_ascii=False, indent=1), encoding='utf-8')

# ---- 7. original 書き出し ----
for name, ts in parts:
    (BOOK / 'original' / name).write_text('\n\n'.join(ts) + '\n', encoding='utf-8')
print('original txt written to', BOOK)
