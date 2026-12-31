import json, glob, sys

def load_entries(bookdir):
    entries = []
    dec = json.JSONDecoder()
    for f in sorted(glob.glob(bookdir + '/figs-json/*.jsonl')):
        text = open(f, encoding='utf-8').read()
        i = 0
        while i < len(text):
            while i < len(text) and text[i] in ' \t\r\n':
                i += 1
            if i >= len(text):
                break
            obj, j = dec.raw_decode(text, i)
            entries.append(obj)
            i = j
    entries.sort(key=lambda e: (e['page'], e['idx']))
    return entries

if __name__ == '__main__':
    es = load_entries(sys.argv[1])
    print(len(es))
