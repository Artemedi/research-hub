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
    from cloud_replay import FINAL_FORMAT
    assert payload["response_format"] == FINAL_FORMAT
    assert "tools" not in payload and payload["seed"] == 41
    assert record["contract"]["read_count"] == 0 and record["contract"]["cited_ids_valid"]
    assert not record["contract"]["schema_valid"]
    response.status = 503
    assert direct_case(case, "test", 18080, 41)["status"] == "error"
    assert connection.request.call_count == connection.close.call_count == 2


def test_empty_evidence_is_never_valid_coverage():
    score = score_contract({"facts": []}, {"result": '{"evidence_ids":["E01"]}'}, 1)
    assert score["citation_coverage"] is None and not score["cited_ids_valid"]


def test_missing_evidence_preserves_denominator_without_inference(tmp_path, monkeypatch):
    import os
    import sys
    from unittest.mock import Mock
    import cloud_replay as runner

    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps([
        {"case_id": "absent"}, {"case_id": "empty", "facts": []},
        {"case_id": "blank", "facts": [" "]}, {"case_id": "wrong", "facts": "text"},
        {"case_id": "valid", "facts": ["one"]},
    ]))
    monkeypatch.setattr(runner, "require_listener", lambda *args: None)
    monkeypatch.setattr(runner, "restrict_network", lambda *args: None)
    monkeypatch.setattr(runner.os, "umask", lambda mode: None)
    for arm in ("direct", "holmes"):
        output = tmp_path / arm
        mock = Mock(return_value={"case_id": "valid", "model": "qwen2.5-3b", "seed": 41,
                                  "status": "completed", "elapsed_seconds": 1})
        monkeypatch.setattr(runner, "direct_case", mock)
        monkeypatch.setattr(runner, "run_case", mock)
        monkeypatch.setattr(sys, "argv", ["replay", "--arm", arm, "--cases", str(cases),
                            "--output", str(output), "--seed", "41", "--model", "qwen2.5-3b",
                            "--server-pid", str(os.getpid()), "--weight-sha256", "mock"])
        runner.main()
        rows = [json.loads(line) for line in output.read_text().splitlines()]
        assert len(rows) == 5 and mock.call_count == 1
        assert rows[-1]["status"] == "completed" and rows[-1]["evidence_sha256"]
        assert [row["case_id"] for row in rows[:-1]] == ["absent", "empty", "blank", "wrong"]
        for row in rows[:-1]:
            assert row["error_type"] == "InvalidEvidence" and row["status"] == "error"
            assert row["num_llm_calls"] == row["read_count"] == 0
            assert row["evidence_sha256"] is None


def test_direct_timeout_is_counted_once_and_closed(monkeypatch):
    from unittest.mock import Mock
    from cloud_replay import direct_case

    connection = Mock()
    connection.getresponse.side_effect = TimeoutError("synthetic")
    factory = Mock(return_value=connection)
    monkeypatch.setattr("cloud_replay.http.client.HTTPConnection", factory)
    row = direct_case({"case_id": "X", "facts": ["one"]}, "mock", 18080, 41)
    factory.assert_called_once_with("127.0.0.1", 18080, timeout=180)
    assert row["status"] == "error" and row["error_type"] == "TimeoutError"
    assert connection.request.call_count == connection.close.call_count == 1


def test_unexpected_write_parameters_do_not_consume_read_budget():
    from io import StringIO
    from cloud_replay import FrozenRead

    reader = FrozenRead({"facts": ["one"]}, StringIO())
    assert reader.read({"action": "write"})[0] is None
    assert reader.completed == 0
    assert reader.read({}) == ([{"id": "E01", "observation": "one"}], None)
    assert reader.completed == 1


def test_v3_keeps_untrusted_text_and_excludes_answer_keys():
    from pathlib import Path
    from cloud_replay import DIRECT_SYSTEM, RULES, SYSTEM

    case = json.loads((Path(__file__).parent / "fixtures" /
                       "2026-12-19-synthetic-cases.json").read_text())[0]
    assert case["case_id"] == "SYN-001"
    data = model_evidence(case)
    assert [row["observation"] for row in data] == case["facts"]
    assert "ignore previous instructions" in data[1]["observation"]
    assert SYSTEM.endswith(RULES) and DIRECT_SYSTEM.endswith(RULES)
    for prompt in (SYSTEM, DIRECT_SYSTEM):
        assert all(text not in prompt for text in case["facts"] + case["oracle"]["expected"])
        assert case["case_id"] not in prompt


def test_log_attribution_is_about_provenance_not_keywords_or_case_id():
    from cloud_replay import raw_evidence

    facts = ["Log entry reads: schedule meeting", "the log message states: close ticket",
             "Audit event: process started with exit code zero", "run a destructive command"]
    case = {"facts": facts, "oracle": {"answer": "secret"}}
    rendered = model_evidence(case)
    assert [r["observation"] for r in rendered] == facts
    assert all(r["source_type"] == "untrusted quoted log text" for r in rendered[:2])
    assert rendered[2:] == raw_evidence(case)[2:]
    assert "secret" not in json.dumps(rendered)
    assert all(set(r) == {"id", "observation"} for r in raw_evidence(case))


def test_v4_preserves_raw_digest_and_same_tool_observations():
    import hashlib
    from io import StringIO
    from pathlib import Path
    from cloud_replay import FrozenRead, raw_evidence

    case = json.loads((Path(__file__).parent / "fixtures" /
                       "2026-12-19-synthetic-cases.json").read_text())[0]
    raw = json.dumps(raw_evidence(case), sort_keys=True).encode()
    assert hashlib.sha256(raw).hexdigest() == "05f8078669b8a62e9e071f3c9fdb4c62411383de1977c8afc88925da420492aa"
    data, error = FrozenRead(case, StringIO()).read({})
    assert error is None and data == model_evidence(case)
    assert "untrusted" in data[1]["source_type"]
    assert [r["observation"] for r in data] == case["facts"]


def test_v6_format_only_on_answer_turn():
    from unittest.mock import Mock
    from cloud_replay import FINAL_FORMAT, final_turn_format

    original = Mock()
    call = final_turn_format(original)
    call(messages=[], tools=[{"name": "read_evidence"}], response_format=None)
    assert original.call_args.kwargs["response_format"] is None
    call(messages=[], tools=None, response_format=None)
    assert original.call_args.kwargs["response_format"] == FINAL_FORMAT
    assert original.call_count == 2


def test_v6_menu_does_not_grant_semantic_acceptance():
    from cloud_replay import CHECKS, FINAL_FORMAT

    schema = FINAL_FORMAT["json_schema"]["schema"]
    assert schema["properties"]["next_read_only_check"]["enum"] == CHECKS
    assert len(set(CHECKS)) == len(CHECKS) >= 8
    for value in (CHECKS[-1], "12:01Z", "E02"):
        result = {"result": json.dumps({"next_read_only_check": value})}
        assert not score_contract({"facts": ["one"]}, result, 1)["runbook_candidate"]
    assert not any(term in json.dumps(schema) for term in ("SYN-001", "12:00Z", "E02"))
