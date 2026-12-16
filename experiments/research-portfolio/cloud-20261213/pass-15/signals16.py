"""Supply pairs.csv, registry and JSON README directory. Output numbered hints only."""
import csv
import json
from pathlib import Path
import re
import sys

if sys.flags.optimize:
    raise SystemExit('Assertions required')
names = next(csv.reader(open(sys.argv[1])))[2:]
cards = {p.parent.name: p for p in Path(sys.argv[2]).glob('projects/*/*/PROJECT.md')}
assert len(names) == len(cards) == 45 and set(names) == set(cards)


def signals(text):
    return ''.join(str(int(bool(re.search(pattern, text, re.I)))) for pattern in (
        r'\b(model|llm|provider|agent|модел\w*|агент\w*)\b',
        r'\b(refus\w*|abstain\w*|blocked|отказ\w*|воздерж\w*)\b',
        r'\b(reason\w*|evidence|обоснован\w*|причин\w*)\b',
        r'\b(tokens?|costs?|budget|токен\w*|затрат\w*|бюджет\w*)\b'))


assert signals('') == '0000' and signals('model refused reason cost') == '1111'
row = next(r for r in csv.reader(open(sys.argv[4])) if r[1] == 'agentic-self-awareness')
assert len(row) == 47 and row.count('U') == 39
print('column,card,readme')
for i, name in enumerate(names, 1):
    if row[i+1] != 'U':
        continue
    card = cards[name].read_text().split('## Исследовательский профиль')[0].split('## Связанные исследования')[0]
    path = Path(sys.argv[3])/(name+'.json')
    doc = ' '.join(line for line in json.loads(path.read_bytes()).splitlines()
                   if not re.search(r'research-hub|paper2project|связанные исследования|/studies/', line, re.I)) if path.exists() else ''
    print(i, signals(card), signals(doc) if doc else 'NA', sep=',')
