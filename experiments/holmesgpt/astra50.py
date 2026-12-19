"""Emit synthetic HolmesGPT decision paths offline. Scripted responses are never scores."""
import json
import sys
from pathlib import Path
from time import perf_counter
from unittest.mock import MagicMock

from holmes.core.llm import LLM
from holmes.core.tool_calling_llm import ToolCallingLLM
from holmes.core.tools import (
    StructuredToolResult, StructuredToolResultStatus, Tool, Toolset, ToolsetStatusEnum,
)
from holmes.core.tools_utils.tool_executor import ToolExecutor
from tests.test_tool_calling_llm import DEFAULT_TOKEN_COUNT, _make_llm_response, _make_mock_tool_call

ROOT = Path("data/results/holmesgpt/astra50")
plan = json.loads((ROOT / "protocol.json").read_text())
bank = json.loads((ROOT / "cases.json").read_text())
sources = plan["tools"]


def investigate(case, choices, answer):
    reads = []

    class Read(Tool):
        def _invoke(self, params, context):
            if params != {} or self.name in reads or len(reads) >= 2:
                raise ValueError("Invalid or repeated read")
            reads.append(self.name)
            return StructuredToolResult(
                status=StructuredToolResultStatus.SUCCESS, data=case["records"][self.name], params={}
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
        if len(calls) <= 2:
            assert kwargs["tools"]
            call = _make_mock_tool_call(tool_call_id=f"read{len(calls)}", tool_name=choices[len(calls)-1])
            call.function.arguments = "{}"
            return _make_llm_response(content="", tool_calls=[call])
        assert len(calls) == 3 and not kwargs.get("tools")
        return _make_llm_response(content=answer)

    llm.completion.side_effect = replay
    ai = ToolCallingLLM(tool_executor=ToolExecutor([toolset]), max_steps=3, llm=llm,
                        tool_results_dir=None)
    messages = [{"role": "system", "content": plan["task"]},
                {"role": "user", "content": case["log"]}]
    result = ai.call(messages).model_dump(mode="json")
    assert result["result"] == answer and reads == list(choices) and len(calls) == 3
    outputs = [calls[i][-1] for i in (1, 2)]
    for name, row in zip(choices, outputs):
        assert row["name"] == name and row["content"].endswith(case["records"][name])
    return outputs


if __name__ == "__main__":
    assert len(bank) == 50 and len(sources) == 5
    started = perf_counter()
    for key, case in bank.items():
        names = list(sources)
        for i, name in enumerate(names):
            other = names[(i + 1) % len(names)]
            rows = investigate(case, [name, other], "control")
            print("FROZEN50", key, json.dumps(rows, separators=(",", ":")))
    print("CONTROL_SECONDS", perf_counter() - started)

    if "--measure" in sys.argv or "--tokenizer" in sys.argv:
        import tiktoken
        enc = tiktoken.get_encoding("o200k_base")

        def tokens(value):
            return len(enc.encode(json.dumps(value, ensure_ascii=False, separators=(",", ":"))))

        print("ENCODING", enc.name, getattr(tiktoken, "__version__", "locked"))
        if "--measure" not in sys.argv:
            assert tokens(plan["task"]) > 0
            sys.exit(0)
        for arm in "AH":
            frozen = json.loads((ROOT / f"{arm}-input.json").read_text())
            assert frozen["plan"] == {"tools": sources, "task": plan["task"]}
            batches = json.loads((ROOT / f"{arm}-run.json").read_text())
            assert len(batches) == 5
            for index, batch in enumerate(batches):
                keys = list(bank)[index*10:index*10+10]
                first, second = batch["choices"]
                assert len(first) == len(second) == len(batch["answers"]) == 10
                t0, t1, t2, t3 = batch["start"], *batch["times"], batch["end"]
                assert t0 <= t1 <= t2 <= t3 and t0 < t3
                initial = [plan["task"], sources, [[k, bank[k]["log"]] for k in keys]]
                packets = [[], []]
                playback = 0.0
                for i, key in enumerate(keys):
                    assert frozen["bank"][key]["log"] == bank[key]["log"]
                    answer = batch["answers"][i]
                    assert len(answer) == 5 and answer[0] == key
                    assert answer[1] in ("confirmed", "insufficient")
                    assert all(isinstance(v, str) and v.strip() for v in answer)
                    names = [first[i], second[i]]
                    assert len(set(names)) == 2 and set(names) <= set(sources)
                    start = perf_counter()
                    if arm == "H":
                        result = investigate(bank[key], names, json.dumps(answer))
                        payload = [row["content"] for row in result]
                    else:
                        payload = [bank[key]["records"][n] for n in names]
                    playback += perf_counter() - start
                    for j, name in enumerate(names):
                        assert payload[j] == frozen["bank"][key]["records"][name][j]
                        packets[j].append([key, name, payload[j]])
                print("MEASURE50", json.dumps(dict(
                    arm=arm, batch=index+1, ms=t3-t0, phases_ms=[t1-t0, t2-t1, t3-t2],
                    replay_ms=round(1000*playback, 3), initial=tokens(initial),
                    evidence=sum(map(tokens, packets)), choices=tokens(first)+tokens(second),
                    answers=tokens(batch["answers"]))))
