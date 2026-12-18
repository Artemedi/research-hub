"""Linux loopback regressions with a synthetic server and no model weights."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

ROOT = Path(__file__).parent
pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="launcher uses procfs")


def test_launcher_child_identity_and_failed_start(tmp_path):
    # Change only the port and synthetic digest in a disposable launcher copy.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    weight = tmp_path / "models/qwen2.5-3b-instruct-q4_k_m.gguf"
    weight.parent.mkdir()
    weight.write_bytes(b"synthetic fixture")
    digest = hashlib.sha256(weight.read_bytes()).hexdigest()
    launcher = tmp_path / "run.sh"
    script = (ROOT / "run_local_replay.sh").read_text()
    script = script.replace("port=18080", f"port={port}").replace(
        "626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d", digest
    )
    launcher.write_text(script)
    shutil.copyfile(ROOT / "cloud_replay.py", tmp_path / "cloud_replay.py")
    python = tmp_path / ".venv/bin/python"
    python.parent.mkdir(parents=True)
    python.symlink_to(sys.executable)
    server = tmp_path / "llama-b13468/llama-server"
    server.parent.mkdir()
    server.write_text("#!/bin/sh\nexit 1\n")
    server.chmod(0o700)

    def launch(name):
        return subprocess.run(
            ["bash", str(launcher), str(tmp_path), "qwen2.5-3b",
             str(ROOT / "fixtures/2026-12-19-synthetic-cases.json"),
             str(tmp_path / name), "41", "SYN-001"],
            env={**os.environ, "REPLAY_ARM": "direct"}, timeout=15, capture_output=True,
        )

    assert launch("dead").returncode != 0
    assert not (tmp_path / "dead").exists()
    posts = []

    class Foreign(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()

        def do_POST(self):
            posts.append(self.path)
            self.send_error(403)

    # The impostor answers health checks while the unrelated child stays alive.
    server.write_text("#!/bin/sh\nexec sleep 12\n")
    with HTTPServer(("127.0.0.1", port), Foreign) as foreign:
        thread = threading.Thread(target=foreign.serve_forever, daemon=True)
        thread.start()
        try:
            result = launch("occupied")
            assert result.returncode != 0
            assert b"does not own the loopback listener" in result.stderr
            assert not posts and not (tmp_path / "occupied").exists()
        finally:
            foreign.shutdown()
            thread.join()

    server.write_text("""#!/usr/bin/env python3
from http.server import HTTPServer, BaseHTTPRequestHandler
import sys
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
    def do_POST(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"choices":[{"message":{"content":"{}"},"finish_reason":"stop"}],"usage":{}}')
HTTPServer(("127.0.0.1", int(sys.argv[sys.argv.index("--port")+1])), Handler).serve_forever()
""")
    assert launch("valid").returncode == 0
    row = json.loads((tmp_path / "valid").read_text())
    assert row["status"] == "completed" and row["arm"] == "direct"
    assert row["runtime"]["weights_sha256"] == [digest]
    assert not row["contract"]["schema_valid"]
    assert (tmp_path / "valid").stat().st_mode & 0o077 == 0


def test_journal_survives_abrupt_interruption(tmp_path):
    program = """
import os
import cloud_replay as runner
def interrupt(case):
    os._exit(37)
runner.model_evidence = interrupt
with open("journal", "x") as journal:
    runner.FrozenRead({"facts": ["one"]}, journal).read({})
"""
    result = subprocess.run([sys.executable, "-B", "-c", program], cwd=tmp_path,
                            env={**os.environ, "PYTHONPATH": str(ROOT.resolve())}, timeout=10)
    assert result.returncode == 37
    assert json.loads((tmp_path / "journal").read_text()) == {"attempt": 1, "status": "started"}
