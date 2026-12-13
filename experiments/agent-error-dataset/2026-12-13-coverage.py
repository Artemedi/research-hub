"""Audit synthetic replay completeness without writing the frozen results."""
import copy
import hashlib
import json
import runpy
from pathlib import Path

root = Path(__file__).parent
raw = (root / 'reference.json').read_bytes()
assert hashlib.sha256(raw).hexdigest() == '4576855cef6a86f05e53cec885c1622f0790a36a88000921d56e78d9c15b76ac'
reference = json.loads(raw)
replay = runpy.run_path(str(root / '2026-11-08-checkpoint-replay-ab.py'))['run']
verify = runpy.run_path(str(root / '2026-11-08-independent-oracle.py'))['verify']
mutations = {'stale_checkpoint', 'forged_event_payload', 'wrong_action_binding',
             'wrong_correction', 'wrong_operation', 'extra_action_field'}


def complete(doc):
    trials = doc['trials']
    cases = {t['case_id'] for t in trials}
    trial_keys = [(t['case_id'], t['repeat']) for t in trials]
    controls = doc['negative_control_results']
    control_keys = [(m['case_id'], m['repeat'], m['mutation']) for m in controls]
    required = {(t['case_id'], t['repeat'], m) for t in trials
                if t['kind'] == 'repairable' for m in mutations}
    return (len(cases) == 30 and len(trial_keys) == len(set(trial_keys)) == 90
            and set(trial_keys) == {(case, i) for case in cases for i in (1, 2, 3)}
            and len(control_keys) == len(required) == 270 and set(control_keys) == required)


result = replay()
assert not verify(result)['failures'] and complete(result)
for group in ('trials', 'negative_control_results'):
    assert result[group] == reference[group]
    damaged = copy.deepcopy(result)
    damaged[group][1] = damaged[group][0]
    assert not verify(damaged)['failures'], 'legacy oracle behavior changed'
    assert not complete(damaged), 'duplicate replaced missing evidence'
print('EVIDENCE AED synthetic exact_trials=90 exact_controls=270 legacy_missed=2 new_rejected=2')
