"""Offline checks for replay isolation and structural scoring."""
from cloud_replay import model_evidence, score_contract
import json


def test_model_input_excludes_oracle_and_metadata():
    case = {"case_id": "X", "facts": ["observation"], "oracle": {"answer": "secret"},
            "source": "private source"}
    assert model_evidence(case) == [{"id": "E01", "observation": "observation"}]


def test_scoring_rejects_unread_or_fabricated_evidence():
    case = {"facts": ["one", "two"], "oracle": {"verdict": "insufficient"}}
    answer = {"verdict": "insufficient", "evidence_ids": ["E01"], "observations": ["one"],
              "hypotheses": [], "unknowns": ["why"], "next_read_only_check": "inspect logs"}
    result = {"result": json.dumps(answer)}
    assert score_contract(case, result, 0)["cited_ids_valid"] is False
    score = score_contract(case, result, 1)
    assert score["schema_valid"] and score["verdict_match"] and score["cited_ids_valid"]
    assert score["citation_coverage"] == 0.5
    answer["evidence_ids"].append("E99")
    assert not score_contract(case, {"result": json.dumps(answer)}, 1)["cited_ids_valid"]


def test_invalid_json_and_wrong_field_types():
    case = {"facts": ["one"]}
    assert score_contract(case, {"result": "not json"}, 1)["json_valid"] is False
    assert score_contract(case, {"result": "[]"}, 1)["json_valid"] is False
    assert score_contract(case, {"result": "{}"}, 1)["schema_valid"] is False


def test_controlled_draft_has_valid_unique_ids_and_anchor_references():
    from pathlib import Path
    cases = json.loads(
        (Path(__file__).parent / "fixtures" / "2026-12-19-controlled-cases-draft.json").read_text()
    )
    assert len({c["case_id"] for c in cases}) == len(cases) == 8
    assert {c["oracle"]["verdict"] for c in cases} == {"confirmed", "insufficient"}
    for case in cases:
        valid = {row["id"] for row in model_evidence(case)}
        assert set(case["oracle"]["anchors"]) <= valid
        assert all(row.keys() == {"id", "observation"} for row in model_evidence(case))
