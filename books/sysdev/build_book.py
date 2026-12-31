#!/usr/bin/env python3
"""『システム開発と「具体と抽象」』組立
- チャンク境界の段落結合は継ぎ目を目視して確定したリストによる
"""
import glob, re, json, shutil, sys, unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent
BOOK = BASE / 'book' / 'システム開発と「具体と抽象」'
CHUNKS = ['001-015','016-030','031-045','046-060','061-075','076-090','091-105','106-120',
          '121-135','136-150','151-165','166-180','181-195','196-210','211-225','226-240','241-246']
SEAM_DIRECT = {'121-135','151-165','181-195'}
DROP_LEDGER = set()

if BOOK.exists():
    shutil.rmtree(BOOK)

blocks = []
for c in CHUNKS:
    cb = [b.strip() for b in (BASE / 'frag' / f'{c}.txt').read_text(encoding='utf-8').split('\n\n') if b.strip()]
    if blocks and cb and c in SEAM_DIRECT:
        blocks[-1] = blocks[-1] + cb[0]; cb = cb[1:]
    blocks.extend(cb)
print('blocks:', len(blocks))

def heading_like(t):
    return len(t) <= 40 and '\n' not in t and not t.endswith(('。','、','：',':'))
out = []
for t in blocks:
    if t.startswith('・') and out:
        pt = out[-1]
        if not pt.startswith('〔') and not heading_like(pt):
            out[-1] = pt + '\n' + t
            continue
    out.append(t)
texts = out
print('blocks after list-merge:', len(texts))

def find_block(pred, start=0):
    for j in range(start, len(texts)):
        if pred(texts[j]):
            return j
    raise ValueError('block not found')

i_hajime = find_block(lambda t: t == 'はじめに')
i_toc    = find_block(lambda t: t == '目次', i_hajime)
i_toc_last = find_block(lambda t: t == '索引', i_toc)
i_ch1 = find_block(lambda t: t.startswith('第1章／'), i_toc_last)
i_ch2 = find_block(lambda t: t == '第2章', i_ch1)
i_ch3 = find_block(lambda t: t == '第3章', i_ch2)
i_ch4 = find_block(lambda t: t == '第4章', i_ch3)
i_ch5 = find_block(lambda t: t == '第5章', i_ch4)
i_owa  = find_block(lambda t: t == 'おわりに', i_ch5)
i_idx  = find_block(lambda t: t == '索引', i_owa)
i_colo = find_block(lambda t: t.startswith('カバーデザイン'), i_idx)
parts = [
    ('00_表紙.txt',       texts[:i_hajime]),
    ('01_はじめに.txt',   texts[i_hajime:i_toc]),
    ('02_目次.txt',       texts[i_toc:i_ch1]),
    ('03_第1章.txt',      texts[i_ch1:i_ch2]),
    ('04_第2章.txt',      texts[i_ch2:i_ch3]),
    ('05_第3章.txt',      texts[i_ch3:i_ch4]),
    ('06_第4章.txt',      texts[i_ch4:i_ch5]),
    ('07_第5章.txt',      texts[i_ch5:i_owa]),
    ('08_おわりに.txt',   texts[i_owa:i_idx]),
    ('09_索引.txt',       texts[i_idx:i_colo]),
    ('10_奥付.txt',       texts[i_colo:]),
]
for name, ts in parts:
    assert ts, name
    print(name, len(ts), 'blocks | first:', ts[0][:30].replace('\n', ' '))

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

for sub in ('original', 'figures', 'book', 'notes', 'cards', 'exports'):
    (BOOK / sub).mkdir(parents=True, exist_ok=True)
serial = {}
crop_index = []
for (name, j, cap), e in zip(markers, fig_entries):
    prefix = name.split('_', 1)[0]
    serial[prefix] = serial.get(prefix, 0) + 1
    safe_cap = re.sub(r'[\s/\\:*?"<>|]+', '', cap)
    fname = f'{prefix}_添付図_{serial[prefix]}_{safe_cap}.png'
    src = BASE / 'crops' / f'p{e["page"]:03d}_{e["idx"]}.png'
    assert src.exists(), src
    shutil.copy(src, BOOK / 'figures' / fname)
    crop_index.append((fname, e['page'], cap))
print('figures written:', sum(serial.values()))
(BASE / 'crop_index.json').write_text(json.dumps(crop_index, ensure_ascii=False, indent=1), encoding='utf-8')

for name, ts in parts:
    (BOOK / 'original' / name).write_text('\n\n'.join(ts) + '\n', encoding='utf-8')
print('original txt written to', BOOK)
