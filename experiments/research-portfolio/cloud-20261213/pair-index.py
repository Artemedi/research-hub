"""Reconcile the dated queue with the catalogue without inferring project benefit."""
import csv
from collections import Counter
import hashlib
from io import StringIO
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
# Sorted PROJECT.md parent IDs extracted from project-registry README at 633313a11820f335f6e7bbacfd0a2c8d19df3a6e.
ROSTER = "2982216add6791d5d1c0b271f2397ac055ccd3bb3d9be61538e7afa2429b2b5a"
PRIOR = {"NO_CONFIRMED_FIT", "NO_CURRENT_FIT", "DOCUMENTED_NO_FIT", "REFERENCE_NO_TARGET"}


def reconcile():
    catalog = json.loads((ROOT / "catalog/entities.json").read_bytes())
    projects = sorted(row["id"] for row in catalog["projects"])
    assert len(set(projects)) == len(projects) == 45
    assert hashlib.sha256("\n".join(projects).encode()).hexdigest() == ROSTER
    decisions = {row["id"]: row for row in catalog["assessments"]}
    earlier = {}
    for item in catalog["current_assessments"]:
        pair = item["study_id"], item["project_id"]
        source = decisions[item["assessment_id"]]
        assert pair == (source["study_id"], source["project_id"]) and pair not in earlier
        earlier[pair] = source["decision"]
    dated = {}
    studies = set()
    for path in (ROOT / "data/results").glob("*/2026-12-13-paper2project.json"):
        row = json.loads(path.read_bytes())
        study = row["study_id"]
        assert study not in studies and study == path.parent.name
        studies.add(study)
        for project in row["projects"]:
            pair = study, project["project_id"]
            assert pair not in dated
            dated[pair] = project["paper2project_decision"]
    priority = {}
    queued = {}
    for line in (HERE / "queue-2026-12-14.md").read_text().splitlines():
        if re.match(r"^\| P[123] \|", line):
            _, level, link, project, status, _ = map(str.strip, line.split("|"))
            study = link[1:link.index("]")]
            assert priority.setdefault(study, level) == level and (study, project) not in queued
            queued[study, project] = status
    assert dated == queued and len(dated) == 269 and dated.keys() <= earlier.keys()
    assert len(earlier) == 572 and len(studies) == 111 and set(priority) == studies
    assert all(s in studies and p in projects for s, p in earlier)

    matrix, extra = StringIO(), StringIO()
    table, backlog = [csv.writer(f, lineterminator="\n") for f in (matrix, extra)]
    table.writerow(["priority", "study", *projects])
    backlog.writerow(["priority", "study", "project", "prior_decision", "assessment_id"])
    totals = Counter()
    ids = {(r["study_id"], r["project_id"]): r["assessment_id"] for r in catalog["current_assessments"]}
    for study in sorted(studies, key=lambda s: (priority[s], s)):
        cells = []
        for project in projects:
            pair = study, project
            if pair in dated:
                state = dated[pair]
            elif pair not in earlier:
                state = "UNASSESSED"
            elif earlier[pair] in PRIOR:
                state = "PRIOR_NO_TARGET"
            else:
                state = "RECHECK"
                backlog.writerow([priority[study], study, project, earlier[pair], ids[pair]])
            cells.append(state)
            totals[state] += 1
        table.writerow([priority[study], study, *cells])
    assert totals["UNASSESSED"] == 4423 and totals["PRIOR_NO_TARGET"] == 244 and totals["RECHECK"] == 59
    print(dict(totals))
    return {"pairs.csv": matrix.getvalue(), "recheck.csv": extra.getvalue()}


if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--write"])
    for filename, data in reconcile().items():
        path = HERE / filename
        if sys.argv[1:]:
            path.write_bytes(data.encode())
        elif path.read_bytes() != data.encode():
            raise SystemExit(f"Outdated coverage in {filename}")
