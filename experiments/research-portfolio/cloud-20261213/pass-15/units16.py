"""Supply PERFORMANCE_NOTES.md at d6061aa and src/utils/normalize.ts at 3b39b97."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

notes, code = [Path(p).read_bytes() for p in sys.argv[1:]]
if sys.flags.optimize or [sha256(x).hexdigest() for x in (notes, code)] != [
    'f15c2ceb9f7dacc9387d8f633af33603ec1d3e0eaa86bb0e4928b270818cb8e9',
    '98adfcf1ebb0aa7793c194b1eb5e8e484004c52288fad0a692bee6c21503a438',
]:
    raise SystemExit('Pinned data and assertions required')
matches = re.findall(r'(?<![\w.+-])(\d+(?:\.\d+)?)[ \t]*([a-z]+)\b', notes.decode())
pairs = [(v, unit) for v, unit in matches if unit in ('s', 'ms')]
assert {u for _, u in pairs} == {'s', 'ms'}
runner = r"""
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
const {tokens, source} = JSON.parse(readFileSync(0, 'utf8'));
const src = stripTypeScriptTypes(source);
const {parseData, normalizeData} = await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));
function toMs(item) {
  const match = /^(\d+(?:\.\d+)?)(ms|s)$/.exec(item);
  if (!match) throw Error('format');
  const n = Number(match[1]) * (match[2] === 's' ? 1000 : 1);
  if (!Number.isFinite(n)) throw Error('range');
  return n;
}
for (const invalid of ['', '1ns', 'NaN', 'Infinity']) assert.throws(()=>toMs(invalid));
const raw = parseData(tokens.join('\n')).flat();
const clean = parseData(['milliseconds',...tokens.map(toMs)].join('\n')).flat();
const rows = [];
for(let i=1;i<clean.length;i+=2) rows.push([clean[i-1],clean[i]]);
const scaled = normalizeData(rows).data.flat();
const maximum = Math.max(...rows.flat());
console.log(JSON.stringify([raw,clean,scaled,rows.flat().map(n=>n/maximum)]));
"""
for seq in (pairs, pairs[::-1]):
    payload = json.dumps(dict(tokens=[v+u for v, u in seq], source=code.decode()))
    raw, clean, scaled, common = json.loads(subprocess.check_output(
        ['node', '--input-type=module', '-e', runner], input=payload, text=True, timeout=20),
        parse_float=Decimal)
    truth = [Decimal(v)*(1000 if unit == 's' else 1) for v, unit in seq]
    even = truth[:len(seq)//2*2]
    expected = [n/max(even) for n in even]
    def errors(values, ref):
        return abs(len(values)-len(ref)) + sum(
            x is None or abs(x-y) > Decimal('1e-9') for x, y in zip(values, ref))
    assert errors(clean, truth) == errors(common, expected) == 0
    assert errors(raw, truth) and errors(scaled, expected)
    print(len(seq), len(seq)-len(raw), raw.count(None), len(even), errors(scaled, expected))
