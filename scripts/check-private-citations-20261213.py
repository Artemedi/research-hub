"""Read the private workspace in place. Emit aggregate counts only."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from paper2project.core import CONDITION, NEGATION, QUANTITY, citation_signals
from paper2project.findings import quote_matches


def require(ok, label):
    if not ok:
        raise ValueError(label)


def audit(workspace):
    root = Path('data/results')
    index = json.loads((root / 'research-portfolio/2026-12-13-paper2project-hub-pass.json').read_text())
    counts = Counter()
    seen = set()
    for entry in index['studies']:
        study = entry['study_id']
        record = json.loads((root / study / '2026-12-13-paper2project.json').read_text())
        report = Path(entry['report_path']).read_text()
        warnings = []
        for project in record['projects']:
            pid = project['p2p_project_id']
            packet = workspace / 'review-packets' / f'{study}-{pid}.json'
            data = json.loads(packet.read_text())
            require(data['project_id'] == pid and data['assessment']['project_id'] == pid,
                    'project mismatch')
            require(data['stale'] == [] and data['analysis_author'] == record['analysis_author'],
                    'stale packet or analysis author mismatch')
            citations = data['assessment']['citations']
            for i, (c, ctx) in enumerate(zip(citations, data['citation_context'], strict=True)):
                doc = ctx['document']
                require(doc['id'] == c['document_id'] and doc.get('evidence_role') != 'package_scaffolding',
                        'invalid document')
                require(doc['owner_kind'] == 'research' or
                        (doc['owner_kind'] == 'project' and doc['owner'] == pid), 'scope')
                if doc['owner_kind'] == 'research':
                    require(doc['snapshot'] == record['research_snapshot'], 'research snapshot')
                else:
                    require(f'(p2p `{pid}`): snapshot `{doc["snapshot"]}`' in report,
                            'project snapshot')
                for key in ('sha256', 'text'):
                    sha = doc[key]
                    require(re.fullmatch('[a-f0-9]{64}', sha), 'invalid digest')
                    raw = (workspace / 'objects' / sha).read_bytes()
                    require(hashlib.sha256(raw).hexdigest() == sha, 'object mismatch')
                    seen.add(sha)
                lines = raw.decode().splitlines()
                start, end = c['start'], c['end']
                require(quote_matches(lines, start, end, c['quote']), 'quote mismatch')
                counts[doc['owner_kind']] += 1
                signals = citation_signals(c['quote'], c['claim'])
                nearby = '\n'.join(lines[max(0, start - 2):start - 1] + lines[end:end + 1])
                if any(rx.search(nearby) and not rx.search(c['quote'])
                       for rx in (NEGATION, CONDITION)):
                    signals.append('CHECK_QUALIFIER_NEAR_QUOTE')
                if 'POSSIBLE_UNIT_MISMATCH' in signals:
                    def units(text):
                        return [(amount.replace(',', '.'), 'ms' if unit == 'мс' else unit)
                                for amount, unit in QUANTITY.findall(text)]
                    if units(c['quote']) == units(c['claim']):
                        counts['same_quantities_ms_alias'] += 1
                warnings.extend((pid, i, code) for code in signals)
            counts['packets'] += 1
        require(Counter(warnings) == Counter((w['project_id'], w['citation_index'], w['code'])
                                              for w in record['citation_warnings']), 'signals differ')
        counts['signals'] += len(warnings)
        counts['studies'] += 1
    counts['objects'] = len(seen)
    return dict(counts)


if __name__ == '__main__':
    print(json.dumps(audit(Path(sys.argv[1])), sort_keys=True))
