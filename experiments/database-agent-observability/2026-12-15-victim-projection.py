"""Static projection control. Supply pinned sp_BlitzLock.sql as the only argument.

Hypothesis: scalar first-victim projection is sufficient for complete victim sets.
Baseline: first ID, alternative: all IDs. Oracle: injected set before serialization.
Require exact sets for empty, single and multiple victims in either order.
This models the selected expressions only, without executing T-SQL.
"""
import hashlib
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

data = Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(data).hexdigest() == '96ef6df96cad6e2007c3f23837ac0cdb70de493a881a6ae1f6d77fed928af6f2'
lines = data.decode('utf-8-sig').splitlines()
expressions = [line for line in lines if '/victim-list/victimProcess/@id' in line]
assert len(expressions) == 3 and all('/victimProcess/@id)[1]' in line for line in expressions)
assert any('WHEN id = victim_id' in line for line in lines)

for count in range(4):
    misses = [0, 0]
    for trial in range(24):
        ids = [f'p{trial}-{i}' for i in range(count)]
        expected = set(ids)
        root = ET.Element('deadlock')
        victims = ET.SubElement(root, 'victim-list')
        for victim in ids[::(-1 if trial % 2 else 1)]:
            ET.SubElement(victims, 'victimProcess', id=victim)
        ET.SubElement(root, 'process', id='unrelated')
        tree = ET.fromstring(ET.tostring(root))
        actual = [v.attrib['id'] for v in tree.findall('./victim-list/victimProcess')]
        for i, projected in enumerate((actual[:1], actual)):
            misses[i] += set(projected) != expected
    print('victims', count, 'cases', 24, 'set_mismatches', misses)
    assert misses == [24 if count > 1 else 0, 0]
