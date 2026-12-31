#!/usr/bin/env python3
"""『具体と抽象』frag 結合プラン作成（stage1: 結合候補の提示のみ）"""
import glob, re, json, unicodedata
from pathlib import Path

CHUNKS = ['001-015','016-030','031-045','046-060','061-075','076-090','091-105',
          '106-120','121-135','136-150','151-165','166-180','181-195','196-207']
BASE = str(Path(__file__).resolve().parent)

flags = {}
for f in sorted(glob.glob(f'{BASE}/figs-json/*.jsonl')):
    for line in open(f):
        d = json.loads(line)
        if 'starts_mid' in d:
            flags[d['page']] = d
joinpages = {n for n in range(1, 207) if flags[n]['ends_mid'] and flags[n+1]['starts_mid']}
joinpages.add(57)

def norm(s):
    return unicodedata.normalize('NFKC', s)

# 目次（016-030 のローカルブロック 10..56）= 見出し集合
tocblocks = [b.strip() for b in open(f'{BASE}/frag/016-030.txt').read().split('\n\n') if b.strip()]
TOC = {norm(b) for b in tocblocks[10:57]}

blocks = []  # (chunk, text)
for c in CHUNKS:
    for b in open(f'{BASE}/frag/{c}.txt').read().split('\n\n'):
        b = b.strip()
        if b:
            blocks.append((c, b))

HIRA = set('ぁあぃいぅうぇえぉおかがきぎくぐけげこごさざしじすずせぜそぞただちぢっつづてでとどなにぬねのはばぱひびぴふぶぷへべぺほぼぽまみむめもゃやゅゆょよらりるれろゎわゐゑをん')
KATA = set('ァアィイゥウェエォオカガキギクグケゲコゴサザシジスズセゼソゾタダチヂッツヅテデトドナニヌネノハバパヒビピフブプヘベペホボポマミムメモャヤュユョヨラリルレロヮワヰヱヲンヴ')
SENT = set('。．！？!?」』')

def is_heading(a):
    if norm(a) in TOC:
        return True
    if re.match(r'^第\s*[0-9０-９]+\s*章', a):
        return True
    if re.fullmatch(r'第[0-9０-９]+章のまとめ', a):
        return True
    return False

def join_kind(a, b):
    """結合すべきなら 'direct'（直結）か 'newline'（改行結合）を返す。"""
    if a.startswith('〔') or b.startswith('〔'):
        return None
    if is_heading(a):
        return None
    if a[-1] in SENT:
        return None
    if b.startswith('・'):
        return None
    # リスト項目の締め（・項目群 → 締め文）は改行結合
    if a.startswith('・') or '\n・' in a:
        if b[0] in HIRA or b[0] in 'といか':
            return 'newline'
        return None
    if a[-1] == '）':
        return 'direct' if b[0] in 'となるをはがにへとやも' else None
    if b[0] in HIRA:
        return 'direct'
    if a[-1] in HIRA or a[-1] in 'はがをにへとやもでしてから':
        return 'direct'
    if a[-1] in KATA and b[0] in KATA:
        return 'direct'
    return None

MANUAL = {609}  # 能||力（具体化能力の跨ぎ）

plan = []
for i in range(len(blocks) - 1):
    c1, a = blocks[i]
    c2, b = blocks[i + 1]
    k = join_kind(a, b)
    if i in MANUAL:
        k = 'direct'
    if k:
        plan.append((i, k, c1))

from collections import defaultdict
fc = defaultdict(int)
for c in CHUNKS:
    lo, hi = int(c[:3]), int(c[4:])
    for n in joinpages:
        if lo <= n <= hi:
            fc[c] += 1
pc = defaultdict(int)
for i, k, c in plan:
    pc[c] += 1
print('chunk        flags  plan')
for c in CHUNKS:
    print(f'{c}   {fc[c]:3d}  {pc[c]:3d}')
print('total plan joins:', len(plan), ' flag joins:', sum(fc.values()))
print()
for i, k, c in plan:
    a = blocks[i][1]; b = blocks[i + 1][1]
    print(f'[{i}] ({c},{k}) A…{a[-24:]} || B {b[:24]}…')
