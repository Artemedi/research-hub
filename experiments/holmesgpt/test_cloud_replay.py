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
    array = score_contract(case, {"result": "[]"}, 1)
    assert array["json_valid"] and not array["schema_valid"]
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


def test_one_physical_read_per_case_across_batches():
    from concurrent.futures import ThreadPoolExecutor
    from io import StringIO
    from threading import Barrier
    from cloud_replay import FrozenRead

    for size in (2, 4, 16, 17):
        journal = StringIO()
        reader = FrozenRead({"facts": ["one"]}, journal)
        barrier = Barrier(size, timeout=5)

        def invoke(_):
            barrier.wait()
            return reader.read({})

        with ThreadPoolExecutor(max_workers=size) as pool:
            outcomes = list(pool.map(invoke, range(size)))
        assert sum(data is not None for data, _ in outcomes) == reader.completed == 1
        assert reader.read({})[0] is None
        events = [json.loads(row)["status"] for row in journal.getvalue().splitlines()]
        assert events == ["started", "completed"] + ["refused"] * size


def test_invalid_params_and_failed_read_do_not_fake_success():
    from io import StringIO
    import pytest
    from cloud_replay import FrozenRead

    journal = StringIO()
    reader = FrozenRead({}, journal)
    assert reader.read({"unexpected": True})[0] is None
    with pytest.raises(KeyError):
        reader.read({})
    assert reader.read({})[0] is None
    assert reader.completed == 0
    assert [json.loads(row)["status"] for row in journal.getvalue().splitlines()] == [
        "invalid", "started", "failed", "refused"
    ]


def test_reject_foreign_listener_even_when_healthy(tmp_path):
    import pytest
    from cloud_replay import require_listener

    (tmp_path / "net").mkdir()
    fd = tmp_path / "42/fd"
    fd.mkdir(parents=True)
    (fd / "3").symlink_to("socket:[123]")
    tcp = tmp_path / "net/tcp"
    tcp.write_text("header\n0: 0100007F:46A0 remote 0A 0 0 0 0 0 124\n")
    with pytest.raises(PermissionError):
        require_listener(42, 18080, tmp_path)
    tcp.write_text(tcp.read_text().replace("124", "123"))
    require_listener(42, 18080, tmp_path)
    with pytest.raises(PermissionError):
        require_listener(42, 18081, tmp_path)


def test_direct_baseline_receives_only_matched_observations(monkeypatch):
    from unittest.mock import Mock
    from cloud_replay import direct_case

    case = {"case_id": "X", "facts": ["one"], "oracle": {"answer": "hidden"}}
    connection = Mock()
    monkeypatch.setattr("cloud_replay.http.client.HTTPConnection", lambda *a, **k: connection)
    response = connection.getresponse.return_value
    response.status = 200
    response.read.return_value = json.dumps({
        "choices": [{"message": {"content": '{"evidence_ids":["E01"]}'}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 42, "completion_tokens": 9},
    })
    record = direct_case(case, "test", 18080, 41)
    payload = json.loads(connection.request.call_args.args[2])
    assert json.loads(payload["messages"][1]["content"].split("\n", 1)[1]) == model_evidence(case)
    assert "hidden" not in str(payload) and "read_evidence" not in str(payload)
    assert "tools" not in payload and payload["seed"] == 41
    assert record["contract"]["read_count"] == 0 and record["contract"]["cited_ids_valid"]
    assert not record["contract"]["schema_valid"]
    response.status = 503
    assert direct_case(case, "test", 18080, 41)["status"] == "error"
    assert connection.request.call_count == connection.close.call_count == 2
