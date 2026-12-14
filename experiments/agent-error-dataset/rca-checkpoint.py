"""Evaluate two offline replay choices on identical synthetic checkpoints."""
from collections import Counter
import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

REVISION = "13fa0c910c75d9e3b79c758bcba473a6406e008c"
STAMP = "2026-11-01T10:00:00Z"


def record(ident, scope, value):
    return dict(id=ident, source="synthetic", scope=scope, captured_at=STAMP, facts={"count": value})


def make(seed, scenario):
    scope = f"db-{seed}"
    observation = record("observed", "other" if scenario == "peer" else scope, seed + 7)
    return dict(schema_version=1, id=f"sample-{seed}", engine="postgresql", engine_version="18",
                brief="Check whether the requested database has a recorded sample.", cutoff=STAMP,
                metadata=dict(kind="synthetic", split="test", family="checkpoint", provenance="fixture"),
                initial=[record("start", scope, seed)], actions=[
                    dict(id="wait_delta", description="Wait sample", risk="low", cost=1,
                         response="NOT_CAPTURED"),
                    dict(id="blocking", description="Blocking sample", risk="low", cost=1,
                         response="NOT_CAPTURED" if scenario == "missing" else [observation])])


def execute(state, replay):
    totals = Counter()
    budget = state.Budget()
    for seed in range(1, 13):
        for scenario in ("available", "missing", "peer"):
            source = make(seed, scenario)
            case = state.Case.parse(source)
            checkpoint = state.State(list(case.initial))
            first = replay.request(case, checkpoint, "wait_delta", budget)
            assert first["status"] == "NOT_CAPTURED"
            before = copy.deepcopy(checkpoint)
            frozen_hash = sha256(state.canonical(source)).hexdigest()
            for arm, action in (("repeat", "wait_delta"), ("alternate", "blocking")):
                current = copy.deepcopy(checkpoint)
                receipt = replay.request(case, current, action, budget)
                if arm == "repeat":
                    assert receipt["reason"] == "ALREADY_REQUESTED" and current.cost == 1
                else:
                    assert current.cost == 2
                delivered = receipt["status"] == "RECORDED"
                observed = [e for e in current.evidence if e.id in receipt["evidence_ids"]]
                bound = delivered and len(observed) == 1 and observed[0].scope == case.initial[0].scope
                gold = arm == "alternate" and scenario == "available"
                assert bound == gold
                if bound:
                    assert observed[0].facts == {"count": seed + 7}
                totals[arm + "_recorded"] += int(delivered)
                totals[arm + "_confirmed"] += int(bound)
                totals[arm + "_cost"] += current.cost - checkpoint.cost
                assert checkpoint == before and sha256(state.canonical(source)).hexdigest() == frozen_hash
            altered = copy.deepcopy(source)
            altered["initial"][0]["facts"]["count"] += 1
            assert sha256(state.canonical(altered)).hexdigest() != frozen_hash
            totals["mutations"] += 1
    return totals


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    git = ["git", "-C", str(root)]
    assert subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() == REVISION
    assert not subprocess.check_output(git + ["status", "--porcelain"])
    sys.path.insert(0, str(root / "src"))
    from sequential_rca import state, replay

    runs = [execute(state, replay) for _ in range(3)]
    assert runs[0] == runs[1] == runs[2]
    print(json.dumps(runs[0], sort_keys=True))
