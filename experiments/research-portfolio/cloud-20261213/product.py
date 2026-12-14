"""Aggregate product names in selected source files. No line or filename output."""
import re
from pathlib import Path

generic = re.compile(r'\bvault\b', re.I)
specific = re.compile(r'\bhashicorp[ /-]+vault\b|\bvault (?:kv|status|read)\b|\bvaultproject\.io\b', re.I)
for positive, negative in [('HashiCorp Vault', 'document vault'), ('vault status', 'vault folder'),
                           ('vaultproject.io', 'asset vault')]:
    assert specific.search(positive) and not specific.search(negative) and generic.search(negative)
totals = [0, 0, 0]
for path in Path('/selected').rglob('*'):
    if not path.is_file() or path.is_symlink():
        continue
    body = path.read_text(errors='replace')
    totals[0] += 1
    totals[1] += bool(generic.search(body))
    totals[2] += bool(specific.search(body))
assert totals[0] > 0
print('EVIDENCE PRODUCT', totals)
