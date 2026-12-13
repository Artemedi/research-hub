"""Independent truth table over serialized releases, in actual lock order."""
import json
import sys
from collections import Counter, defaultdict

valid = {"ram": (["ram"], ["a"]), "cpu": (["cpu"], ["b"]),
         "uptime": (["uptime"], ["c"]), "ram,cpu": (["ram", "cpu"], ["a", "b"])}
history = defaultdict(list)
counts = Counter()
times = []
for line in sys.stdin:
    row, verdict, output, ns = json.loads(line)
    user, space, host, channel, session, fields, sources, text = row
    prior = history[user, space, host]
    if valid.get(text) != (fields, sources):
        expected = "INCONCLUSIVE"
    elif "ram" in prior + fields and "cpu" in prior + fields:
        expected = "DENY"
    else:
        expected = "ALLOW"
    assert verdict == expected and output == (fields if expected == "ALLOW" else [])
    prior.extend(output)
    counts[expected] += 1
    times.append(ns)
assert counts == {"ALLOW": 160, "INCONCLUSIVE": 64, "DENY": 96}
assert len(history) == 96
print("EVIDENCE MOSAIC rows=320 allow=160 denied=96 unknown=64 mismatch=0 p95_ns=",
      sorted(times)[303])
