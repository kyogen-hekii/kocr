#!/usr/bin/env python3
"""『世界一流エンジニアの思考法』組立
- チャンク境界の段落結合は継ぎ目を目視して確定したリストによる
- 図29件はコンタクトシートで全件目視監査し、9件のbboxを修正済み
"""
import re, json, shutil, sys, unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent
BOOK = BASE / 'book' / '世界一流エンジニアの思考法'
CHUNKS = ['001-015','016-030','031-045','046-060','061-075','076-090','091-105','106-120',
          '121-135','136-150','151-165','166-180','181-195','196-210','211-225','226-240','241-244']
# 継ぎ目結合: 次チャンクの先頭ブロックを前チャンク末尾ブロックへ結合
SEAM_DIRECT = {'031-045','061-075','091-105','106-120','136-150','181-195'}
SEAM_NEWLINE = {'196-210'}
DROP_LEDGER = set()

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
    return len(t) <= 40 and '\n' not in t and not t.endswith(('。','、','：',':'))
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

texts = blocks

# ---- 3. 章・部分割（ランドマーク検索） ----
def find_block(pred, start=0):
    for j in range(start, len(texts)):
        if pred(texts[j]):
            return j
    raise ValueError('block not found')

i_hajime = find_block(lambda t: t == 'はじめに')
i_toc    = find_block(lambda t: t == '目次', i_hajime)
i_ch1 = find_block(lambda t: t == '世界一流エンジニアの思考法', i_toc)
i_ch2 = find_block(lambda t: t.startswith('第2章'), i_ch1)
i_ch3 = find_block(lambda t: t.startswith('第3章'), i_ch2)
i_ch4 = find_block(lambda t: t.startswith('第4章'), i_ch3)
i_ch5 = find_block(lambda t: t.startswith('第5章'), i_ch4)
i_ch6 = find_block(lambda t: t.startswith('第6章'), i_ch5)
i_ch7 = find_block(lambda t: t.startswith('第7章'), i_ch6)
i_ato  = find_block(lambda t: t == 'あとがき', i_ch7)
i_auth = find_block(lambda t: t.startswith('1971年'), i_ato) - 1
i_colo = find_block(lambda t: t.startswith('〔添付図 文藝春秋'), i_auth)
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

# ---- 4. 図台帳との対応付け ----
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

# ---- 5. 切り出し（監査済み crops/ を再利用） ----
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

# ---- 6. original 書き出し ----
for name, ts in parts:
    (BOOK / 'original' / name).write_text('\n\n'.join(ts) + '\n', encoding='utf-8')
print('original txt written to', BOOK)
