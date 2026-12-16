"""Append investigated leads to the dated queue without exposing names by default."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
registry, evidence = sys.argv[1:3]
docs = {p.stem: json.loads(p.read_bytes()) for p in Path(evidence).glob('*.json')
        if p.stem != 'project-registry'}
fingerprint = hashlib.sha256(json.dumps(docs, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
if fingerprint != '0cc98644dc256c3d20c6b1ec5b0fb47d74e7148ca7e237f4d72aa181f11489de':
    raise SystemExit('README snapshot changed. Reassess targets before assigning positions.')
screen = subprocess.run([sys.executable, '-IB', str(here/'readmes.py'), registry, evidence, '--local'],
                        capture_output=True, check=True)
if screen.stdout != (here/'readmes.csv').read_bytes():
    raise SystemExit('Ranking changed')
leads = {}
for line in screen.stderr.decode().splitlines():
    priority, key, *projects = line.split()
    leads[key] = projects
# One-based positions within the exact local ranking, never generalize across snapshots.
checked = {'avalanchebench': 1, 'benchshield': 2, 'toolgrad': 2,
           'decision-geometry-harness': 1, 'chartli': (2, 1), 'kvset': 1, 'geoagent': (2, 1),
           'goal-aware-dynamic-collaboration': 1, 'memory-centric-continual-learning': 1,
           'transferable-tool-selection': 1, 'cursor-token-efficiency': 1,
           'experienceindex': (2, 1), 'anthropic-agent-automations': (2, 1),
           'anthropic-unhobbling': (2, 1), 'auto-ontology': (2, 1), 'claude-swarm': 1,
           'behavior-beyond-text': 1, 'maadbench': 1, 'jetstream': (2, 1),
           'novafabric': (2, 1), 'agent-transfer-protocol': 1,
           'awesome-codex-subagents': (2, 1), 'concordat': 1, 'covert-assistance': (2, 1),
           'depthline': 1, 'drift-inspector': 1, 'exactly-once-limbo': 1,
           'harness2': (2, 1), 'hyperresearch': (3, 2, 1),
           'julia-1': (2, 1), 'local-knowledge-graph': (2, 1),
           'microsoft-skill-recorder': (2, 1), 'open-steps': (3, 2, 1),
           'reva': (2, 1), 'silent-cue-loss': 1, 'statecomp': 1,
           'understand-anything': (3, 2, 1), 'warp-skill-doctor': (3, 2, 1),
           'yahont-ce': (2, 1), 'tencent-teamai-cli': 1}
direct = {'agentic-self-awareness': (1, 3, 4, 29, 31, 33, 42),
          'geoagent': (18,), 'database-agent-observability': (18,), 'benchshield': (19,), 'karpathy-autoresearch': (19,)}
names = next(csv.reader((here.parent/'pairs.csv').open()))[2:]
queue = subprocess.check_output([sys.executable, '-IB', str(here/'resume.py')], text=True)
rows = list(csv.DictReader(io.StringIO(queue)))
writer = csv.writer(sys.stdout, lineterminator='\n')
writer.writerow(['priority', 'study', 'open', 'unassessed', 'unreviewed_leads'])
for row in rows:
    key = row['study']
    targets = list(leads.get(key, []))
    columns = set(map(int, row['open_columns'].split()))
    positions = checked.get(key, ())
    if isinstance(positions, int):
        positions = (positions,)
    for position in sorted(positions, reverse=True):
        target = targets.pop(position-1)
        col = names.index(target)+1
        assert col not in columns
        columns.add(col)
        if '--local' in sys.argv:
            print('BLOCKED', row['priority'], key, col, file=sys.stderr)
    for col in direct.get(key, ()):
        assert 1 <= col <= len(names) and col not in columns and names[col-1] not in targets
        columns.add(col)
        if '--local' in sys.argv:
            print('BLOCKED', row['priority'], key, col, file=sys.stderr)
    writer.writerow([row['priority'], key, len(columns),
                     int(row['unscreened_content'])-len(positions)-len(direct.get(key, ())), len(targets)])
    if '--local' in sys.argv and targets:
        print(row['priority'], key, *(names.index(t)+1 for t in targets), file=sys.stderr)
