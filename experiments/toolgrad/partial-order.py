"""Compare reported order with a separately observed read-only tool trace."""
import itertools
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

base = runpy.run_path(str(Path(__file__).with_name("paper2project-chain-evidence.py")))
TOOL = """
import sys
for name in sys.argv[1]:
    with open(name, 'r', encoding='ascii') as f:
        print(name, int(f.read()), flush=True)
"""
CASES = [(seq, seq) for seq in map("".join, itertools.permutations("ABC"))]
CASES += [("AC", "AC"), ("ABBC", "ABBC"), ("ADC", "ADC"), ("AC", "ABC")]


def evaluate(App, native):
    counts = {arm: dict(tp=0, tn=0, fp=0, fn=0) for arm in ("exact", "observed")}
    with TemporaryDirectory() as directory:
        root = Path(directory)
        app = App(root / "workspace")
        fixture = base["fixture"](app, root)
        for seed in range(1, 9):
            for index, name in enumerate("ABCD"):
                (root / name).write_text(str(seed + index), encoding="ascii")
            expected = {"state": 3 * seed + 3, "steps": "ABC"}
            plan = base["register"](app, *fixture, expected, ("state", "steps"))
            for index, (requested, claimed) in enumerate(CASES):
                truth = requested in ("ABC", "BAC")
                output = subprocess.check_output(
                    [sys.executable, "-IB", "-c", TOOL, requested], cwd=root,
                    text=True, timeout=5)
                events = [line.split() for line in output.splitlines()]
                trace = "".join(name for name, value in events)
                if trace != requested:
                    raise AssertionError("instrumentation drift")
                canonical = "".join(sorted(trace[:2])) + trace[2:]
                observations = {
                    "exact": {"state": expected["state"], "steps": claimed},
                    "observed": {"state": sum(int(value) for _, value in events),
                                 "steps": canonical if trace == claimed else "invalid"},
                }
                for arm, actual in observations.items():
                    result = base["passes"](app, native, plan, f"run-{seed}-{index}-{arm}",
                                            expected, actual)
                    counts[arm][("t" if truth == result else "f") + ("p" if result else "n")] += 1
    return counts


if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve()
    git = ["git", "-C", str(target)]
    if (subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() != base["REVISION"]
            or subprocess.check_output(git + ["status", "--porcelain"])):
        raise SystemExit("unexpected checkout")
    sys.path.insert(0, str(target / "src"))
    from paper2project import execution
    from paper2project.core import App

    first = evaluate(App, execution)
    if first != evaluate(App, execution):
        raise AssertionError("repeat drift")
    print(json.dumps(first, sort_keys=True))
    if first["observed"] != dict(tp=16, tn=64, fp=0, fn=0):
        raise AssertionError("observed arm failed")
