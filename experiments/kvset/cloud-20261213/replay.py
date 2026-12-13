"""Offline KVSET comparison. Only the original CLI runs inside Podman."""
import hashlib
import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REV = 'fab8ac99017e4ca6f22c811ee874b72a2e1a7296'
TREE = '356ac8580d290dec5e76a24eb0daa610db3291f2'
METRICS = ('page_hits', 'prefix_hit_pages', 'page_misses')


def oracle(requests, pages, width):
    # Literal token prefixes, no hashes or reuse-distance computation.
    cache = []
    hits = prefix = misses = 0
    for request in requests:
        contiguous = True
        for end in range(width, len(request) + 1, width):
            key = request[:end]
            if key in cache:
                cache.remove(key)
                hits += 1
                prefix += int(contiguous)
            else:
                misses += 1
                contiguous = False
            cache.append(key)
            if len(cache) > pages:
                cache.pop(0)
    return [hits, prefix, misses]


def cases():
    yield 'baseline', [[9, 1, 2], [8, 1, 2]], 1, 6
    yield 'candidate', [[1, 2, 9], [1, 2, 8]], 1, 6
    yield 'eviction', [[1, 2, 3], [1, 2, 3]], 1, 2
    yield 'exact-fit', [[1, 2, 3], [1, 2, 3]], 1, 3
    yield 'partial', [[1, 2, 3], [1, 2, 4]], 2, 1
    traces = [list(t) for t in itertools.product((1, 2, 3), repeat=4)]
    for width in (1, 2):
        for size in (1, 3, 6, 12):
            yield f'grid-{width}-{size}', traces + traces[::-1], width, size


def inputs():
    for name, requests, width, pages in cases():
        raw = ''.join(json.dumps(r, separators=(',', ':')) + '\n' for r in requests).encode()
        yield name, raw, dict(sha256=hashlib.sha256(raw).hexdigest(),
                              width=width, capacity=10 * width * pages,
                              expected=oracle(requests, pages, width))


def main(source, image):
    def git(obj):
        return subprocess.check_output(['git', '-C', source, 'rev-parse', obj], text=True).strip()

    if git('HEAD') != REV or git('HEAD:src') != TREE:
        raise ValueError('author revision mismatch')
    plan = json.loads((HERE / 'reference.json').read_text())
    if plan != {name: case for name, _, case in inputs()}:
        raise ValueError('frozen plan mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # Export only pinned blobs. The checkout and Git credentials stay outside.
        for path in subprocess.check_output(
                ['git', '-C', source, 'ls-tree', '-r', '--name-only', REV, 'src'],
                text=True).splitlines():
            dest = root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(subprocess.check_output(['git', '-C', source, 'show', REV + ':' + path]))
        for name, raw, case in inputs():
            (root / 'input.jsonl').write_bytes(raw)
            command = ['podman', 'run', '--rm', '--pull=never', '--network=none',
                       '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
                       '--memory=512m', '--cpus=1', '--pids-limit=64', '--timeout=60',
                       '-v', f'{root}:/lab:ro', image, 'python3', '-B', '/lab/src/token_ids_replay.py',
                       '/lab/input.jsonl', '--kv-bytes-per-token', '10', '--page-size', str(case['width']),
                       '--capacities', str(case['capacity']) + 'B', '--warm-up-percent', '0',
                       '--out-format', 'json']
            result = json.loads(subprocess.check_output(command, timeout=90, stderr=subprocess.PIPE))
            row = result['results'][0]
            actual = [row[k] for k in METRICS]
            print(json.dumps(dict(case=name, actual=actual, **case)), flush=True)
            if (row['requested_capacity_bytes'] != case['capacity']
                    or result['page_size_tokens'] != case['width']
                    or any(type(n) is not int for n in actual) or actual != case['expected']):
                raise ValueError(name)
    print('KVSET matched:', len(plan), 'cases', REV, image)


if __name__ == '__main__':
    main(*sys.argv[1:])
