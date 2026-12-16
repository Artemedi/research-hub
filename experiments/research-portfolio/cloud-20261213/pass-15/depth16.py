"""Supply src/math.ts at dd17be5. Node 24, built-ins only, no browser or feeds."""
from decimal import Decimal as D
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

source = Path(sys.argv[1]).read_bytes()
if sys.flags.optimize or sha256(source).hexdigest() != 'd4a03f674ef5049dfb48735a1522ddb69533b5a20a7791cf96160df727078eaf':
    raise SystemExit('Pinned source and assertions required')
runner = """
import { stripTypeScriptTypes } from 'node:module';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const {source,cases} = JSON.parse(readFileSync(0,'utf8'));
const code = stripTypeScriptTypes(source);
const {executeBook} = await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
for (const x of [0,-1,NaN,Infinity]) assert.throws(()=>executeBook(cases[0][0],x,'buy',0,100),/targetQuantity/);
console.log(JSON.stringify(cases.map(args=>executeBook(...args))));
"""


def evaluate(cases):
    payload = json.dumps(dict(source=source.decode(), cases=cases))
    return json.loads(subprocess.check_output(['node', '--input-type=module', '-e', runner],
                                              input=payload, text=True, timeout=20))


def fixture(side, depth, qty, fee, venue):
    book = {name: [[100+sign*(venue+i+1), i+1] for i in reversed(range(depth))]
            for name, sign in [('asks', 1), ('bids', -1)]}
    return book, float(qty), side, float(fee), 100


def values(qty, filled, gross, total, fee, sign):
    return [filled, qty-filled, gross, fee, total, gross/filled, sign*(total-100*filled)*100/filled]


def reference(side, depth, qty, fee, venue):
    sign = 1 if side == 'buy' else -1
    fills = [max(D(0), min(qty, D(hi))-lo) for lo, hi in [(0, 1), (1, 3), (3, 6)][:depth]]
    gross = sum(n*(100+sign*(venue+i+1)) for i, n in enumerate(fills))
    cost = gross*fee/100
    return values(qty, sum(fills), gross, gross+sign*cost, cost, sign)


def confirmed(book, quantity, side, result):
    levels = book['asks' if side == 'buy' else 'bids']
    available = sum(D(str(size)) for _, size in levels)
    return result['fullyFilled'] and available >= D(str(quantity))


groups = list(product(('buy', 'sell'), (1, 3), map(D, ('0.5', '1', '2.5', '6', '8')),
                      map(D, ('0', '0.1', '0.2'))))
for reverse in (False, True):
    keys = [(*g, v) for g in groups for v in range(5)]
    if reverse:
        keys.reverse()
    outputs = dict(zip(keys, evaluate([fixture(*k) for k in keys]), strict=True))
    for arm in ('BA' if reverse else 'AB'):
        errors = rankings = 0
        for g in groups:
            side, depth, q, fee = g
            sign = 1 if side == 'buy' else -1
            expected, observed = [], []
            for v in range(5):
                ref = reference(*g, v)
                if ref[1] == 0:
                    expected.append((sign*ref[4], v))
                if arm == 'A':
                    gross = q*(100+sign*(v+1))
                    costs = gross*fee/100
                    result = values(q, q, gross, gross+sign*costs, costs, sign)
                    full = True
                else:
                    out = outputs[(*g, v)]
                    filled = D(str(out['filledQuantity']))
                    gross = D(str(out['grossQuote']))
                    result = [filled, q-filled, gross, D(str(out['feeQuote'])),
                              D(str(out['effectiveQuote'])), gross/filled, D(str(out['slippageBps']))]
                    full = out['fullyFilled']
                    assert confirmed(fixture(*g, v)[0], q, side, out) == (ref[1] == 0)
                    assert 0 <= filled <= q and out['targetQuantity'] == float(q)
                if full:
                    observed.append((sign*result[4], v))
                errors += (full != (ref[1] == 0) or any(
                    abs(a-b) > D('0.01' if i == 6 else '1e-8') for i, (a, b) in enumerate(zip(ref, result))))
            rankings += [v for _, v in sorted(expected)] != [v for _, v in sorted(observed)]
        print(arm, 'errors/300', errors, 'rank_errors/60', rankings)
        assert errors > 0 if arm == 'A' else errors == rankings == 0

edge = fixture('buy', 1, D('1.0000000005'), D(0), 0)
item, = evaluate([edge])
print('edge', item['filledQuantity'], item['fullyFilled'])
assert item['fullyFilled'] and item['filledQuantity'] < item['targetQuantity']
assert not confirmed(*edge[:3], item)
