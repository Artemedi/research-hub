"""Supply analytics/schema.sql, analytics/cli.py and src/utils/normalize.ts."""
import ast
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from types import SimpleNamespace

files = [Path(p).read_bytes() for p in sys.argv[1:]]
if sys.flags.optimize or [sha256(f).hexdigest() for f in files] != [
    '1a7566860a04444f97eb56eb09811697d3d4b66ec6e7981fbc80743b780101cf',
    'e1ba0f660de8aafc0b4f97c937b02babfabcd6afb111a7742e5ef932a603de4f',
    '98adfcf1ebb0aa7793c194b1eb5e8e484004c52288fad0a692bee6c21503a438']:
    raise SystemExit('Pinned files and assertions required')
fn, = [f for f in ast.parse(files[1]).body if getattr(f, 'name', '') == 'cmd_list_snapshots']
scope = dict(json=json, sqlite3=sqlite3)
exec(compile(ast.Module([fn], []), 'cli.py', 'exec'), scope)
runner = r"""
import {readFileSync} from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const {source, packets, header} = JSON.parse(readFileSync(0,'utf8'));
const code = Buffer.from(stripTypeScriptTypes(source)).toString('base64');
const {parseChartInput} = await import('data:text/javascript;base64,'+code);
console.log(JSON.stringify(packets.map(text => {
  let records;
  try { records = JSON.parse(text).snapshots; }
  catch(e) { if (e instanceof SyntaxError) return null; throw e; }
  const lines = records.map(r => [r.snapshot_id,r.uptime_hours ?? 0].join(' '));
  if (header) lines.unshift('id hours');
  return parseChartInput(lines.join('\n')).rows;
})));
"""
cases = []
with tempfile.TemporaryDirectory() as root:
    for i in range(12):
        for extras in ([], [None, -1], [None, -1, math.inf]):
            path = Path(root)/str(len(cases))
            db = sqlite3.connect(path)
            db.executescript(files[0].decode())
            start = i*10
            expected = [[start, 1e-8], [start+1, 0], [start+2, i+1.5]]
            invalid = [start+3+j for j in range(len(extras))]
            for key, value in expected + list(zip(invalid, extras, strict=True)):
                db.execute('INSERT INTO snapshots(snapshot_id,captured_at_utc,uptime_hours) VALUES(?,?,?)',
                           (str(key), f'2026-01-01T00:00:{59-key%10}Z', value))
            db.commit()
            db.close()
            stream = StringIO()
            with redirect_stdout(stream):
                scope['cmd_list_snapshots'](SimpleNamespace(timeline_db=path, json=True))
            cases.append((stream.getvalue(), expected, invalid))

for order in ('AB', 'BA'):
    batch = cases if order == 'AB' else cases[::-1]
    for arm in order:
        packets = []
        rejected = 0
        for raw, expected, invalid in batch:
            if arm == 'A':
                packets.append(raw)
                continue
            kept, removed = [], []
            for row in json.loads(raw)['snapshots']:
                v = row['uptime_hours']
                if type(v) in (float, int) and math.isfinite(v) and v >= 0:
                    kept.append(row)
                else:
                    removed.append(int(row['snapshot_id']))
            assert removed == invalid
            rejected += len(removed)
            packets.append(json.dumps(dict(snapshots=kept), allow_nan=False))
        for header in ([False, True] if arm == 'B' else [False]):
            payload = json.dumps(dict(source=files[2].decode(), packets=packets, header=header))
            rows = json.loads(subprocess.check_output(['node', '--input-type=module', '-e', runner],
                                                      input=payload, text=True, timeout=20))
            expected = [r[1] for r in batch]
            print(order, arm, header, 'invalid JSON', rows.count(None), 'rejected', rejected,
                  'exact packets', sum(x == y for x, y in zip(rows, expected, strict=True)))
            if arm == 'A':
                assert rows.count(None) == 12 and all(x != y for x, y in zip(rows, expected, strict=True))
            elif header:
                assert rows == expected and rejected == 60
            else:
                assert rows == [r[1:] for r in expected]
