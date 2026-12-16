"""Run after binding.py against the same checkout. No model or database calls."""
import ast
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import runpy
import sys

base = runpy.run_path(str(Path(__file__).with_name('binding.py')))
cases = [json.loads(p.read_bytes()) for p in base['cases']]
source = (base['src']/'agents.py').read_bytes()
assert hashlib.sha256(source).hexdigest() == 'e7933711f714611393a18b42a8dde3a256fe82dadc1e34b3161c2345d291ac0e'
order, = [ast.literal_eval(node.iter) for node in ast.walk(ast.parse(source))
          if isinstance(node, ast.For) and ast.unparse(node.target) == 'action_id']
parsed = base['state']['Case']


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def context(batch):
    pool = [(c['id'], a['id'], a['response']) for c in batch for a in c['actions']
            if isinstance(a['response'], list) and a['response']]

    def take(key):
        return [r for cid, aid, r in pool if (cid, aid) == key]

    full = [r for _, _, r in pool]
    sizes = [0, 0]
    wrong = 0
    for case in batch:
        for action in case['actions']:
            response = action['response']
            if not isinstance(response, list) or not response:
                continue
            cid, aid = case['id'], action['id']
            result = take((cid, aid))
            assert result == [response]
            assert not take((cid, 'missing')) and not take(('missing', aid))
            wrong += [r for _, a, r in pool if a == aid] != [response]
            sizes[0] += len(encode(full))
            sizes[1] += len(encode(result))
    assert sizes[1] < sizes[0] and wrong > 0
    return len(pool), wrong, sizes


def memory(batch):
    def key(c):
        return c['id'] + '/' + parsed.parse(c).snapshot_hash

    a = {c['id']: c['brief'] for c in batch}
    b = {key(c): c['brief'] for c in batch}
    stale = lost = 0
    for c in batch:
        updated = dict(c, brief=c['brief']+' [updated]')
        stale += a[c['id']] != updated['brief']
        assert key(updated) not in b
        b[key(updated)] = a[c['id']] = updated['brief']
    for c in batch:
        updated = dict(c, brief=c['brief']+' [updated]')
        lost += a[c['id']] != c['brief']
        assert b[key(c)] == c['brief'] and b[key(updated)] == updated['brief']
        assert key(dict(c, brief='unknown')) not in b
    assert stale == lost == 6
    return stale, lost, len(encode(a)), len(encode(b))


def choose(brief, catalog):
    def words(text):
        return re.findall('[a-z]+', text.lower())

    docs = {a['id']: Counter(words(a['id']+' '+a['description']))
            for a in catalog if a['risk'] == 'low'}
    if not docs:
        return None, None
    n = len(docs)
    avg = sum(t.total() for t in docs.values())/n

    def score(doc):
        total = 0
        for word in words(brief):
            df = sum(word in d for d in docs.values())
            tf = doc[word]
            total += math.log((n+1)/(df+0.5))*tf*2.2/(tf+1.2*(.25+.75*doc.total()/avg))
        return total

    return next((a for a in order if a in docs), None), min(docs, key=lambda a: (-score(docs[a]), a))


def selection(batch):
    hits = [0, 0]
    empty = 0
    for c in batch:
        catalog = parsed.parse(c).brief_context()['actions']
        assert all('response' not in a for a in catalog)
        brief = c['brief']
        picked = choose(brief, catalog)
        banned = dict(id='not_allowed', risk='forbidden', description=brief)
        assert picked == choose(brief, [banned, *reversed(catalog)]) == choose(brief, catalog[::-1])
        assert choose(brief, [banned]) == (None, None)
        gold = {a['id'] for a in c['actions'] if a['risk'] == 'low'
                and isinstance(a['response'], list) and a['response']}
        empty += not gold
        for i, action in enumerate(picked):
            assert action in {a['id'] for a in catalog if a['risk'] == 'low'}
            hits[i] += action in gold
    return len(batch), empty, hits


for test in (context, memory, selection):
    result = test(cases)
    assert result == test(cases[::-1])
    print(test.__name__, result)
