"""Reproduce the exact metric branch of a pinned public scorer in offline CI."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import time


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def measure(score, reverse):
    counts = dict(retry=0, corrected=0, held=0, rejected=0, invalid=0, initial=0)
    traces = []
    durations = [0, 0]
    for i in range(24)[::-1 if reverse else 1]:
        name = f'step-{i}'
        path = f'rows.{i%3}.count'
        # Truth is defined before observations and does not consult the scorer.
        truth = path if i < 12 else None
        value = i+10
        rows = [{} for _ in range(3)]
        rows[i%3]['count'] = value if i < 16 else value+1 if i < 20 else str(value)
        if 12 <= i < 16:
            rows[(i+1)%3]['count'] = value
        canonical = json.dumps({'rows': rows}, sort_keys=True)
        arms = {arm: dict(result=json.loads(canonical), exit_code=0, timed_out=False, error=None)
                for arm in ('baseline', 'candidate')}
        saved = digest(arms)

        def evaluate(selector):
            return score(dict(kind='reproduction', metrics=[dict(name=name, path=selector,
                         expected={'baseline': value, 'candidate': value})]), arms)

        old = 'result.count'
        checks, reproduced, _ = evaluate(old)
        assert not reproduced and len(checks) == 2 and all('error' in x for x in checks)
        counts['initial'] += 1
        event = digest(checks)
        receipt = (saved, name, event)
        traces.append((i, receipt))

        def propose(snapshot, action, citation):
            if (snapshot, action, citation) != (digest(arms), name, digest(checks)):
                return None
            options = [f'rows.{j}.count' for j, r in enumerate(arms['candidate']['result']['rows'])
                       if type(r.get('count')) is int]
            return options[0] if len(options) == 1 else None

        for arm in ([1, 0] if (i+reverse)%2 else [0, 1]):
            start = time.perf_counter_ns()
            if arm == 0:
                counts['retry'] += int(evaluate(old)[1])
            else:
                selected = propose(*receipt)
                success = selected is not None and evaluate(selected)[1]
                counts['corrected'] += int(success)
                counts['held'] += int(selected is None)
                counts['rejected'] += int(selected is not None and not success)
                assert (selected is None) == (12 <= i < 16 or i >= 20)
                assert success == (truth is not None)
                if success:
                    assert selected == truth
                    assert json.loads(canonical)['rows'][i%3]['count'] == value
            durations[arm] += time.perf_counter_ns()-start
        for field in range(3):
            changed = list(receipt)
            changed[field] += '-other'
            assert propose(*changed) is None
            counts['invalid'] += 1
        assert digest(arms) == saved
    assert list(counts.values()) == [0, 12, 8, 4, 72, 24]
    print('EVIDENCE REPLAY', reverse, counts, 'elapsed_ns', durations, digest(sorted(traces)))
    return sorted(traces)


if __name__ == '__main__':
    source = Path(sys.argv[1]).read_bytes()
    assert hashlib.sha256(source).hexdigest() == 'c59b42f5c9651f9805348b39db08837d9faff360255480e286c343a024e610a1'
    functions = [f for f in ast.parse(source).body if isinstance(f, ast.FunctionDef)
                 and f.name in ('score', 'strict_equal', 'extract', 'matches')]
    assert len(functions) == 4
    namespace = {'ARMS': ('baseline', 'candidate')}
    exec(compile(ast.Module(body=functions, type_ignores=[]), 'execution.py', 'exec'), namespace)
    assert measure(namespace['score'], False) == measure(namespace['score'], True)
