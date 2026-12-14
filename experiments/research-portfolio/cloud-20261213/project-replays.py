"""CI only. Run after the synthetic rootless qualification step."""
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

CASES = (
    ("anthropic-agent-automations", "source-bookmarks", None, None),
    ("covert-assistance", "recipient-authority", None, None),
    ("concordat", "approval-binding", "miladsikaroudi/concordat", "26fd8b1c3a823a4c6be39eedbe370a241623a4cc"),
    ("harness2", "final-selection", "google-research/harness2", "6868817518876de8fd170c6a8354daca273b6191"),
    ("daedalus", "frozen-bank", "illuin-tech/daedalus", "2f78c7f9343926e2088a88907d61571079ec411e"),
    ("htn-orchestrate", "deferred-expansion", "ycdeng-ntu/htn-orchestrate", "0bccf18d813298e5c2a33961dbf56b907bd8b133"),
)
CONTROLS = ("--rm", "--pull=never", "--network=none", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--pids-limit=96", "--memory=1g", "--cpus=1",
            "--timeout=120", "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=384m,mode=1777")
POSTGRES = "docker.io/library/postgres@sha256:c699303802144847d238196173655dbbecf7a96aeca1565f2b02eb671a1f0b6b"


def output(*args):
    return subprocess.check_output(args, text=True, timeout=180).strip()


def build(folder, base, install):
    (folder / "Containerfile").write_text(f"FROM {base}\nRUN {install}\n")
    output("podman", "build", "--iidfile", folder / "image", folder)
    return (folder / "image").read_text().strip()


def compare(study, reference, report, image):
    expected = json.loads(reference.read_bytes())
    actual = json.loads(report)
    metadata = {}
    if study in ("concordat", "harness2"):
        for key in ("python", "platform") if study == "harness2" else ("python",):
            metadata[key] = [expected.pop(key), actual.pop(key)]
        assert metadata["python"][1].startswith("3.12.")
        if study == "harness2":
            assert metadata["platform"] == ["win32", "linux"]
    data = json.dumps(actual, sort_keys=True, allow_nan=False)
    if data != json.dumps(expected, sort_keys=True, allow_nan=False):
        raise ValueError(f"{study} differs from reference")
    print("EVIDENCE BATCH", study, hashlib.sha256(data.encode()).hexdigest(), image,
          json.dumps(metadata, sort_keys=True), flush=True)


def replay(folder, study, name, repository, revision):
    base = "docker.io/library/python:3.11-bookworm" if study == "daedalus" else "docker.io/library/python:3.12-bookworm"
    if study == "htn-orchestrate":
        image = build(folder, base, "pip install --no-cache-dir --only-binary=:all: pydantic==2.12.5")
    elif study == "concordat":
        image = build(folder, base, "pip install --no-cache-dir --only-binary=:all: hatchling==1.27.0")
    else:
        output("podman", "pull", base)
        image = output("podman", "image", "inspect", "--format", "{{.Id}}", base)
    path = Path("experiments", study, name + ".py").resolve()
    cmd = ["podman", "run", *CONTROLS, "-v", f"{path}:/check.py:ro",
           "-e", "HOME=/tmp", "-e", "GIT_OPTIONAL_LOCKS=0"]
    args = ["python3", "-IB", "/check.py"]
    if repository:
        checkout = folder / "source"
        output("git", "init", "-q", checkout)
        git = ["git", "-C", checkout]
        output(*git, "fetch", "--no-tags", "--depth=1", f"https://github.com/{repository}.git", revision)
        output(*git, "checkout", "-q", "--detach", "FETCH_HEAD")
        assert output(*git, "rev-parse", "HEAD") == revision
        cmd += ["-v", f"{checkout}:/source:ro"]
        args.append("/source")
        if study == "concordat":
            args = ["sh", "-ec", "cp -r /source /tmp/pkg; pip install -q --no-index --no-deps "
                    "--no-build-isolation --target /tmp/site /tmp/pkg; PYTHONPATH=/tmp/site python3 -B /check.py /source"]
        if study == "daedalus":
            args = ["python3", "-IB", "-c", BANK_AUDIT, "/source"]
    result = output(*cmd, image, *args)
    if study == "daedalus":
        original, alternate = result.split("\nDIAGNOSTIC\n")
        observed = json.loads(original)
        reference = json.loads(Path("data/results/daedalus/2026-11-26-frozen-bank.json").read_bytes())
        if observed != reference:
            print("BYTE_MISMATCH", hashlib.sha256(original.encode()).hexdigest(), flush=True)
            for arm, pair in json.loads(alternate).items():
                bank = observed["results"][arm]
                assert pair["native"] == [bank["bank_sha256"], bank["bank_bytes"]]
                print("BANK", arm, json.dumps(pair), flush=True)
                bank["bank_sha256"], bank["bank_bytes"] = pair["crlf"]
            assert observed == reference
            print("CRLF_ONLY", study, flush=True)
            # Separate portability control. Re-run the unmodified solver with Windows text I/O.
            result = output(*cmd, image, "python3", "-IB", "-c", WINDOWS_WRITE, "/source")
        else:
            result = original
    compare(study, Path("data/results", study, f"2026-11-26-{name}.json"), result, image)


WINDOWS_WRITE = """
import runpy
from pathlib import Path
from unittest.mock import patch
write = Path.write_text
def windows(path, data, **kwargs):
    return write(path, data, newline='\\r\\n', **kwargs)
with patch.object(Path, 'write_text', windows):
    runpy.run_path('/check.py', run_name='__main__')
"""


BANK_AUDIT = """
import hashlib, json, runpy
from pathlib import Path
from unittest.mock import patch
read = Path.read_bytes
seen = {}
def digest(data):
    return [hashlib.sha256(data).hexdigest(), len(data)]
def observe(path):
    data = read(path)
    if path.name in ("three_success_bank.json", "reviewed_bank.json"):
        pair = dict(native=digest(data), crlf=digest(data.replace(b'\\n', b'\\r\\n')))
        assert seen.setdefault(path.stem, pair) == pair
    return data
with patch.object(Path, 'read_bytes', observe):
    runpy.run_path('/check.py', run_name='__main__')
print('DIAGNOSTIC')
print(json.dumps(seen))
"""


def jetstream(folder):
    image = build(folder, POSTGRES, "apt-get update && apt-get install -y --no-install-recommends python3-venv ca-certificates"
                  " && python3 -m venv /opt/lab && /opt/lab/bin/pip install --only-binary=:all: duckdb==1.5.4")
    source = Path("experiments/jetstream/twin-maintenance.py").resolve()
    script = """
set -eu
export PGHOST=/tmp PGDATA=/tmp/pgdata HOME=/tmp
initdb --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject -U postgres >/dev/null
pg_ctl -l /tmp/pg.log -o "-c listen_addresses='' -k /tmp -c shared_buffers=32MB -c autovacuum=off" -w start >/dev/null
trap 'pg_ctl -m fast -w stop >/dev/null' EXIT
/opt/lab/bin/python -IB - <<'PY'
import json, runpy, subprocess
from unittest.mock import patch
lab = runpy.run_path('/check.py')
original = subprocess.Popen
def local_psql(args, **kwargs):
    if args[:5] != ['docker','exec','-i','local','psql']:
        raise ValueError("unexpected process")
    return original(args[4:], **kwargs)
with patch.object(subprocess, 'Popen', local_psql):
    print(json.dumps(lab['run']('local')))
PY
"""
    result = output("podman", "run", *CONTROLS, "--user", "postgres", "--entrypoint", "/bin/bash",
                    "-v", f"{source}:/check.py:ro", image, "-c", script)
    compare("jetstream", Path("data/results/jetstream/2026-11-25-twin-maintenance.json"), result, image)


if __name__ == "__main__":
    failed = []
    for case in (*CASES, ("jetstream",)):
        try:
            with TemporaryDirectory() as temp:
                if case[0] == "jetstream":
                    jetstream(Path(temp))
                else:
                    replay(Path(temp), *case)
        except (ValueError, AssertionError, OSError, subprocess.SubprocessError) as error:
            failed.append(case[0])
            print("BLOCKED", case[0], type(error).__name__, flush=True)
    if failed:
        raise SystemExit(", ".join(failed))
