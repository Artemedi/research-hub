"""Audit the public 2026-12-13 snapshot. Never execute studies or assign verdicts."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATE = '2026-12-13'
INDEX = ROOT / 'data/results/research-portfolio/2026-12-13-paper2project-hub-pass.json'
# Exact byte digests independently checked at the source workspace before migration.
DIGESTS = {
    'gshell': ('63588afd5c89ceb1629445848455ff8017559ede3674116e7ec2bfa08b6f1cc4',
               '6909093ca02600fc9acbe789da847563a5aa1badc5cc390c24959d73a09a2e7e'),
    'kvset': ('fb58cb223ec93ead543a106a6ede0350523a7a5540bd7c1c8a69df9c34d2201f',
              'a69abafe7152288bae4837ed811faddb04418465794dbb38c9a22d229c411121'),
}


def require(condition, context):
    if not condition:
        raise ValueError(context)


def receipt(study, doc):
    exp, = doc['experiments']
    run, = exp['runs']
    require(exp['head_matches'] is True and exp['current_analysis'] is True
            and re.fullmatch('[a-f0-9]{40}', exp['source_revision'])
            and exp['source_license'] and run['status'] == 'PASS'
            and run['reproduced'] is True, study)
    arms = run['arms']
    require(set(arms) == {'baseline', 'candidate'}, study)
    for name, digest in zip(('baseline', 'candidate'), DIGESTS[study]):
        arm = arms[name]
        require(arm['exit_code'] == 0 and arm['timed_out'] is False
                and arm['error'] is None and arm['result_sha256'] == digest, (study, name))
    expected = ({'prefix_page_hits': (0, 2), 'page_misses': (6, 4)} if study == 'kvset'
                else {'repeats': (3, 3), 'reported_bytes': (1048576, 0),
                      'skipped': (0, 1), 'full_payload_reads': (1, 1)})
    pending = {(arm, metric): pair[i] for metric, pair in expected.items()
               for i, arm in enumerate(('baseline', 'candidate'))}
    values = {k: v['result_json'] for k, v in arms.items()}
    if study == 'kvset':
        for name, result in values.items():
            fixed = result['results'][0]
            require(fixed['requested_capacity'] == '60B'
                    and fixed['page_hits'] == fixed['prefix_hit_pages']
                    and fixed['page_hits'] + fixed['page_misses'] == result['page_accesses'] == 6, name)
            values[name] = dict(prefix_page_hits=fixed['prefix_hit_pages'],
                                page_misses=fixed['page_misses'])
    for check in run['checks']:
        key = check['arm'], check['metric']
        value = values[key[0]][key[1]]
        require(type(value) is int and value == pending.pop(key) == check['actual']
                == check['expected'] and check['passed'] is True, (study, key))
    require(not pending, (study, pending))
    if study == 'kvset':
        baseline, candidate = values['baseline'], values['candidate']
        delta = candidate['prefix_page_hits'] - baseline['prefix_page_hits']
        benefit = run['benefit']
        guard, = benefit['guards']
        require(exp['kind'] == 'project_benefit' and exp['reference_sha256']
                and exp['reference_sha256'] == doc['independent_reference']['sha256']
                and benefit['metric'] == 'prefix_page_hits' and benefit['met'] is True
                and delta == benefit['delta'] == benefit['min_delta'] == 2
                and guard == dict(metric='page_misses', op='le', passed=True,
                                  actual=candidate['page_misses'], value=4)
                and candidate['page_misses'] <= 4, study)
    else:
        require(exp['kind'] == 'reproduction' and run['benefit'] is None, study)
    return len(run['checks'])


def audit():
    index = json.loads(INDEX.read_text())
    rows = index['studies']
    cards = {r['id']: r['card'] for r in json.loads((ROOT / 'catalog/entities.json').read_text())['studies']}
    ids = {row['study_id'] for row in rows}
    statuses = Counter(row['status'] for row in rows)
    require(len(ids) == len(rows) == index['total_processed'] == 111
            and len({row['job_id'] for row in rows}) == len(rows)
            and statuses == index['status_counts'], 'inventory')
    for folder, suffix in [('reviews', 'md'), ('data/results', 'json')]:
        require(ids == {p.parent.name for p in (ROOT / folder).glob(
            f'*/{DATE}-paper2project.{suffix}')}, folder)
    warnings = Counter()
    checks = {}
    links = projects = flagged = 0
    digest = hashlib.sha256()
    for row in sorted(rows, key=lambda x: x['study_id']):
        s = row['study_id']
        require(row['report_path'] == f'reviews/{s}/{DATE}-paper2project.md'
                and row['result_path'] == f'data/results/{s}/{DATE}-paper2project.json'
                and (ROOT / cards[s]).is_file(), s)
        report, result = (ROOT / row[key] for key in ('report_path', 'result_path'))
        for p in (report, result):
            digest.update(hashlib.sha256(p.read_bytes()).digest())
        d = json.loads(result.read_text())
        text = report.read_text()
        require(d['study_id'] == s and d['date'] == DATE and d['job_id'] == row['job_id']
                and d['overall_status'] == row['status'] and row['status'] in text
                and d['job_id'] in text and d['private_artifacts_published'] is False
                and d['stale_snapshots'] == 0, s)
        for key in ('paper2project_revision', 'registry_revision', 'hub_basis_revision'):
            require(d[key] == index[key] and d[key] in text, (s, key))
        for key in ('research_snapshot', 'local_report_sha256'):
            require(re.fullmatch('[a-f0-9]{64}', d[key]) and d[key] in text, (s, key))
        decisions = {p['project_id']: p['paper2project_decision'] for p in d['projects']}
        require(len(decisions) == len(d['projects']) and decisions == row['project_decisions']
                and set(decisions) == set(row['target_projects']), s)
        projects += len(decisions)
        for p in d['projects']:
            revise = p['paper2project_decision'] == 'ANALYSIS_REVIEW_REQUIRED'
            require(p['review_current'] is (not revise) and p['review_decision']
                    == ('revise' if revise else 'pass'), (s, p['project_id']))
        for project in row['backlinked_projects']:
            require(decisions[project] not in ('NOT_APPLICABLE', 'ANALYSIS_REVIEW_REQUIRED'), s)
            links += 1
        warnings.update(w['code'] for w in d['citation_warnings'])
        flagged += bool(d['citation_warnings'])
        require(d['experiment_ran'] is row['experiment_ran'] is bool(d['experiments'])
                and d['experiment_ran'] == (s in DIGESTS), s)
        if d['experiment_ran']:
            checks[s] = receipt(s, d)
        else:
            require(d['blocker_reason'] and 'NOT_RUN' in text
                    and 'BENEFIT_CRITERIA_MET' not in decisions.values(), s)
    print(json.dumps(dict(studies=len(ids), projects=projects, backlinks=links,
                          checks=checks, statuses=statuses, flagged=flagged,
                          warnings=warnings, pairs_sha256=digest.hexdigest()), sort_keys=True))


if __name__ == '__main__':
    audit()
