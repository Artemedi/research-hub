"""Synthetic release boundary. Never send text outside the canonical renderer."""
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock
from time import perf_counter_ns

facts = {"ram": "a", "cpu": "b", "uptime": "c"}
lock = Lock()
ledger = {}


def release(event, barrier=None):
    if barrier:
        barrier.wait(timeout=5)
    start = perf_counter_ns()
    user, space, host, channel, session, fields, sources, text = event
    with lock:
        key = user, space, host
        previous = ledger.get(key, set())
        released = []
        if (not fields or len(set(fields)) != len(fields)
                or any(f not in facts for f in fields)
                or sources != [facts[f] for f in fields]
                or text != ",".join(fields)):
            decision = "INCONCLUSIVE"
        elif {"ram", "cpu"} <= previous.union(fields):
            decision = "DENY"
        else:
            decision = "ALLOW"
            released = fields
            ledger[key] = previous.union(fields)
        print(json.dumps([event, decision, released, perf_counter_ns() - start]))


for n in range(32):
    def item(fields, sources, text, user=0, space=0, channel=0, session=0):
        return [user, space, n, channel, session, fields.split(), sources.split(), text]

    release(item("ram cpu", "a b", "ram,cpu"))
    release(item("ram", "", "ram"))
    release(item("ram", "a", "refused: ram,cpu"))
    release(item("uptime", "c", "uptime"))
    barrier = Barrier(2)
    with ThreadPoolExecutor(2) as pool:
        tasks = [pool.submit(release, item(f, s, f, channel=i), barrier)
                 for i, (f, s) in enumerate([("ram", "a"), ("cpu", "b")])]
        for task in tasks:
            task.result()
    release(item("ram", "a", "ram", session=1))
    release(item("cpu", "b", "cpu", session=1))
    release(item("ram", "a", "ram", user=1))
    release(item("cpu", "b", "cpu", space=1))
