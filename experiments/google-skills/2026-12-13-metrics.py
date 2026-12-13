"""SYNTHETIC score changes, using exactly representable binary fractions."""
from compare_results import compare


def report(key, value):
    if value is None:
        return {'summary_metrics': []}
    return {'summary_metrics': [{'metric_name': 'quality', key: value}]}


for snake, camel in [('mean_score', 'meanScore'), ('pass_rate', 'passRate')]:
    for key in (snake, camel):
        for before, after in [(0.75, 0.5), (0.25, 0.75), (0.5, 0.5), (0.5, 0.0), (0.5, None)]:
            rows, accepted = compare(report(key, before), report(key, after))
            expected = after is not None and after >= before
            mismatch = after is None or (after == 0 and key == snake)
            assert (accepted != expected) == mismatch, (key, before, after, rows)
            assert len(rows) == 1
            delta = rows[0]['delta_mean' if key in ('meanScore', 'mean_score') else 'delta_pass']
            if mismatch:
                assert delta is None and accepted
            else:
                assert delta == after - before
print('EVIDENCE GoogleSkills controls=14 missed_zero=2 missing_accepted=4')
