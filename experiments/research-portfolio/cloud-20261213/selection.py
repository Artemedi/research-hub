"""Static text retrieval only. Neither commands nor target modules are executed."""
import ast
from collections import Counter
import math
from pathlib import Path
import re

queries = {
    'compare': ['compare two snapshots', 'diff snapshots', 'contrast states', 'сравнить снимки'],
    'trends': ['calculate snapshot trends', 'trends over time', 'historical direction', 'динамика показателей'],
    'report': ['generate report', 'produce a report', 'summary output', 'отчёт'],
    'index-coverage': ['show index coverage', 'index coverage for objects', 'covered tables', 'покрытие индексами'],
    'list-snapshots': ['list all snapshots', 'list snapshots', 'available versions', 'список снимков'],
}
tokens = lambda s: Counter(re.findall(r'\w+', s.lower()))
docs = {}
for node in ast.walk(ast.parse(Path('/cli.py').read_bytes())):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'add_parser':
        name = ast.literal_eval(node.args[0])
        if name in queries:
            help_text, = [ast.literal_eval(k.value) for k in node.keywords if k.arg == 'help']
            docs[name] = tokens(name+' '+help_text)
assert set(docs) == set(queries)
avg = sum(sum(d.values()) for d in docs.values())/len(docs)


def rank(query):
    scores = {}
    for key, d in docs.items():
        total = 0
        for t in tokens(query):
            df = sum(t in doc for doc in docs.values())
            total += math.log(1+(len(docs)-df+0.5)/(df+0.5))*2.2*d[t]/(
                d[t]+1.2*(0.25+0.75*sum(d.values())/avg))
        if total > 0:
            scores[key] = total
    return sorted(scores, key=lambda k: (-scores[k], k))


hits = [[0]*3 for _ in range(4)]
for expected, prompts in queries.items():
    for group, prompt in enumerate(prompts):
        for i in range(5):
            result = rank(prompt+' case'+str(i))
            assert set(result) <= docs.keys()
            for j, options in enumerate([docs, result[:1], result[:3]]):
                hits[group][j] += int(expected in options)
assert all(not rank(f'unrelated{i} missing') for i in range(20))
print('EVIDENCE SELECTION', hits, 'abstained=20')
