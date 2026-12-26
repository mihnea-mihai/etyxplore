import json

PREFIXES = ['χαρτ', 'χάρτ', 'χάρτ']

def word_has_khart(w):
    return any(p in w for p in PREFIXES)

entries = []   # lines where the entry's own word contains χαρτ
mentions = 0   # lines that only mention χαρτ in templates/senses/etc.

with open('input/raw_khart_grep.txt', 'r', encoding='utf-8') as f:
    for row in f:
        line_no_s, _, js = row.partition(':')
        line_no = int(line_no_s)
        try:
            obj = json.loads(js)
        except Exception as e:
            print(f"PARSE_ERROR line {line_no}: {e}")
            continue
        word = obj.get('word', '')
        if word_has_khart(word):
            entries.append((line_no, word, obj.get('lang_code', ''),
                            obj.get('lang', ''), obj.get('pos', ''),
                            obj.get('etymology_number', '')))
        else:
            mentions += 1

print(f"entries whose WORD contains χαρτ/χάρτ: {len(entries)}")
print(f"lines merely mentioning χαρτ (templates/senses): {mentions}")
print()
print("=== ALL entries with word containing χαρτ (raw dump line numbers) ===")
for e in sorted(entries):
    print('\t'.join(str(x) for x in e))

print()
print("=== entries with word EXACTLY χαρτί or χαρτίον (any accent variant) ===")
import unicodedata
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s)
                   if unicodedata.category(c) != 'Mn')
for e in sorted(entries):
    if norm(e[1]) in ('χαρτι', 'χαρτιον'):
        print('\t'.join(str(x) for x in e))
