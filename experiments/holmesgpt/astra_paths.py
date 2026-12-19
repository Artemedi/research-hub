"""Emit synthetic HolmesGPT decision paths offline. Scripted responses are never scores."""
import json
from pathlib import Path
from unittest.mock import MagicMock

from holmes.core.llm import LLM
from holmes.core.tool_calling_llm import ToolCallingLLM
from holmes.core.tools import (
    StructuredToolResult, StructuredToolResultStatus, Tool, Toolset, ToolsetStatusEnum,
)
from holmes.core.tools_utils.tool_executor import ToolExecutor
from tests.test_tool_calling_llm import DEFAULT_TOKEN_COUNT, _make_llm_response, _make_mock_tool_call

from cloud_replay import CHECKS, FIELDS, ROLE, RULES

PLAN = Path("data/results/holmesgpt/2026-12-19-astra-triage-plan.json")
SYSTEM = ROLE + "Choose one evidence source by calling one tool with {}. Then answer. " + RULES


def investigate(case, sources, choice, answer):
    reads = []

    class Read(Tool):
        def _invoke(self, params, context):
            if params != {} or reads:
                raise ValueError("Only one parameterless read allowed")
            reads.append(self.name)
            return StructuredToolResult(
                status=StructuredToolResultStatus.SUCCESS, data=case[self.name], params={}
            )

        def get_parameterized_one_liner(self, params):
            return self.description

    tools = [Read(name=name, description=desc) for name, desc in sources.items()]
    toolset = Toolset(name="incident", description="Frozen read-only sources",
                      tools=tools, enabled=True, status=ToolsetStatusEnum.ENABLED)
    llm = MagicMock(spec=LLM)
    llm.model = "gpt-6.3-astra"
    llm.count_tokens.return_value = DEFAULT_TOKEN_COUNT
    llm.get_context_window_size.return_value = 128000
    llm.get_maximum_output_token.return_value = 4096
    llm.get_max_token_count_for_single_tool.return_value = 4096
    calls = []

    def replay(*args, **kwargs):
        messages = kwargs["messages"] if "messages" in kwargs else args[0]
        calls.append(json.loads(json.dumps(messages, default=str)))
        if len(calls) == 1:
            assert kwargs["tools"]
            call = _make_mock_tool_call(tool_call_id="read1", tool_name=choice)
            call.function.arguments = "{}"
            return _make_llm_response(content="", tool_calls=[call])
        assert len(calls) == 2 and not kwargs.get("tools")
        return _make_llm_response(content=answer)

    llm.completion.side_effect = replay
    ai = ToolCallingLLM(tool_executor=ToolExecutor([toolset]), max_steps=2, llm=llm,
                        tool_results_dir=None)
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": "\n".join(case["logs"])}]
    result = ai.call(messages).model_dump(mode="json")
    assert result["result"] == answer and reads == [choice] and len(calls) == 2
    assert case[choice] in str(calls[1]) and case["oracle"] not in str(calls)
    assert all(case[key] not in str(calls) for key in sources if key != choice)
    return calls[1][2:]


if __name__ == "__main__":
    plan = json.loads(PLAN.read_text())
    for case in plan["cases"]:
        for name in plan["sources"]:
            transcript = investigate(case, plan["sources"], name, "transport control")
            print("PATH_CONTROL", case["id"], name, json.dumps(transcript))

    choices = json.loads(Path("data/results/holmesgpt/2026-12-19-astra-choices.json").read_text())
    for case in plan["cases"]:
        selection = choices[case["id"]]
        assert selection["arguments"] == {}
        path = investigate(case, plan["sources"], selection["name"], "awaiting answer")
        print("ASTRA_SELECTED", case["id"], json.dumps(path))

    answers = json.loads(Path("data/results/holmesgpt/2026-12-19-astra-answers.json").read_text())
    assert set(answers) == {"A", "H", "E"}
    for arm, batch in answers.items():
        assert set(batch) == set(choices)
        for case in plan["cases"]:
            key = case["id"]
            answer = batch[key]
            assert set(answer) == set(FIELDS)
            assert answer["verdict"] in {"confirmed", "insufficient"}
            assert answer["next_read_only_check"] in CHECKS
            actionable = answer["next_read_only_check"] in CHECKS[:-1]
            for field in ("observations", "hypotheses", "unknowns", "evidence_ids"):
                assert isinstance(answer[field], list)
                assert all(isinstance(item, str) for item in answer[field])
            assert len(answer["unknowns"]) == 1 and answer["observations"]
            name = choices[key]["name"]
            visible = case["logs"] + ([] if arm == "A" else [case[name]])
            assert answer["evidence_ids"] and set(answer["evidence_ids"]) <= {row[:3] for row in visible}
            if arm == "H":
                investigate(case, plan["sources"], name, json.dumps(answer))
            print("ASTRA_CONTRACT", arm, key, answer["verdict"], "actionable", actionable)
