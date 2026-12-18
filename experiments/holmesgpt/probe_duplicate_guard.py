#!/usr/bin/env python3
"""Isolate upstream repeat protection without a model or private evidence."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from holmes.core.llm import LLM
from holmes.core.tool_calling_llm import ToolCallingLLM
from holmes.core.tools import (
    StructuredToolResult,
    StructuredToolResultStatus,
    Tool,
    Toolset,
    ToolsetStatusEnum,
)
from holmes.core.tools_utils.tool_executor import ToolExecutor


def probe(record_params: bool, parallel: bool, full_loop: bool = False) -> dict:
    calls: list[int] = []
    barrier = Barrier(4, timeout=10) if parallel else None
    lock = Lock()

    class ReadTool(Tool):
        name: str = "read_probe"
        description: str = "Read a fixed synthetic observation"

        def _invoke(self, params, context):
            with lock:
                calls.append(1)
            if barrier:
                barrier.wait()
            return StructuredToolResult(
                status=StructuredToolResultStatus.SUCCESS,
                data="benign immutable evidence",
                params=params if record_params else None,
            )

        def get_parameterized_one_liner(self, params):
            return "Read synthetic observation"

    executor = ToolExecutor([Toolset(
        name="probe", description="synthetic", enabled=True,
        status=ToolsetStatusEnum.ENABLED, tools=[ReadTool()],
    )])
    llm = MagicMock(spec=LLM)
    llm.get_max_token_count_for_single_tool.return_value = 4096
    llm.count_tokens.return_value = SimpleNamespace(total_tokens=20)
    ai = ToolCallingLLM(tool_executor=executor, llm=llm, max_steps=4, tool_results_dir=None)
    previous = []

    def invoke(i):
        call = SimpleNamespace(id=f"c{i}", function=SimpleNamespace(name="read_probe", arguments="{}"))
        return ai._invoke_llm_tool_call(call, previous).to_client_dict()

    if full_loop:
        # Use the pinned upstream test helpers only for LLM response/context
        # construction. Tool execution and batch scheduling are unmodified.
        from tests.test_tool_calling_llm import (
            DEFAULT_TOKEN_COUNT,
            _make_context_limiter_passthrough,
            _make_llm_response,
            _make_mock_tool_call,
        )
        llm.count_tokens.return_value = DEFAULT_TOKEN_COUNT
        llm.get_context_window_size.return_value = 128000
        llm.get_maximum_output_token.return_value = 4096
        llm.model = "gpt-4o"
        tool_calls = [
            _make_mock_tool_call(tool_call_id=f"c{i}", tool_name="read_probe", arguments={})
            for i in range(4)
        ]
        llm.completion.side_effect = [
            _make_llm_response(content="", tool_calls=tool_calls),
            _make_llm_response(content="done"),
        ]
        with patch("holmes.core.tool_calling_llm.compact_if_necessary",
                   side_effect=_make_context_limiter_passthrough):
            result = ai.call([{"role": "user", "content": "Read the observation"}])
        assert result.result == "done"
        outcomes = [r.to_client_dict() for r in result.tool_calls]
    elif parallel:
        # Match the upstream batching pattern: every worker receives the same
        # previous-results list before any of the simulated tool calls finishes.
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(invoke, range(4)))
            previous.extend(outcomes)
    else:
        outcomes = []
        for i in range(2):
            result = invoke(i)
            outcomes.append(result)
            previous.append(result)
    return {
        "explicit_params": record_params,
        "parallel_batch": parallel,
        "full_upstream_loop": full_loop,
        "attempts": len(outcomes),
        "actual_tool_invocations": len(calls),
        "statuses": [x["result"]["status"] for x in outcomes],
    }


def main():
    rows = [probe(False, False), probe(True, False), probe(True, True), probe(True, True, True)]
    print(json.dumps(rows, indent=2))
    # These are observed behavior assertions, not a desired-state test.
    assert [r["actual_tool_invocations"] for r in rows] == [2, 1, 4, 4], rows
    assert rows[1]["statuses"] == ["success", "error"], rows
    assert rows[2]["statuses"] == rows[3]["statuses"] == ["success"] * 4, rows


if __name__ == "__main__":
    main()
