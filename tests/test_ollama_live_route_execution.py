from __future__ import annotations

import asyncio
import json
import os
from typing import Any

import pytest

from agent.src.llm_client import OllamaLLMClient
from mcp_bridge.src.tools import nav_tools, valhalla_tools
from mock_nav_backend.src.mock_nav_service import MockNavConfig, MockNavState
from mcp_bridge.src.adapters.valhalla_adapter_mock import MockValhallaAdapter


class InMemoryNavAdapter:
    def __init__(self, state: MockNavState) -> None:
        self._state = state

    async def get_robot_status(self) -> dict[str, Any]:
        return self._state.snapshot()

    async def get_geo_pose_history(self) -> dict[str, Any]:
        return self._state.geo_pose_history()

    async def get_current_pose(self) -> dict[str, Any]:
        return self._state.snapshot()["pose"]

    async def validate_goal(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._state.validate_goal(payload)

    async def navigate_to_pose(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._state.navigate(payload)

    async def cancel_navigation(self) -> dict[str, Any]:
        return self._state.cancel()

    async def get_navigation_status(self) -> dict[str, Any]:
        return self._state.navigation_status()

    async def compute_path(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._state.compute_path(payload)

    async def clear_local_costmap(self) -> dict[str, Any]:
        return {"cleared": True, "scope": "local", "backend_mode": "mock"}

    async def clear_global_costmap(self) -> dict[str, Any]:
        return {"cleared": True, "scope": "global", "backend_mode": "mock"}

    async def execute_navigation_skill(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._state.execute_navigation_skill(payload)

    async def cancel_mission(self) -> dict[str, Any]:
        return {"cancelled": False, "message": "mission cancellation is outside this live route test"}


def _build_openai_tools(tool_names: set[str]) -> list[dict[str, Any]]:
    specs = [tool for tool in nav_tools.tool_specs() + valhalla_tools.tool_specs() if tool.name in tool_names]
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.input_schema,
            },
        }
        for tool in specs
    ]


async def _dispatch_tool(
    name: str,
    arguments: dict[str, Any],
    *,
    nav_adapter: InMemoryNavAdapter,
    valhalla_adapter: MockValhallaAdapter,
    tool_memory: dict[str, Any],
) -> dict[str, Any]:
    tool_args = dict(arguments)
    if name == "match_gps_trace" and "trace_points" not in tool_args:
        last_geo_history = tool_memory.get("last_geo_history")
        if last_geo_history is not None:
            tool_args["trace_points"] = last_geo_history.get("trace_points", [])

    if name == "route_between_semantic_places":
        last_match = tool_memory.get("last_matched_position")
        if last_match is None:
            return {
                "tool": name,
                "ok": True,
                "result": {"ok": False, "message": "call match_gps_trace first to identify the semantic start position"},
            }
        tool_args["start_name"] = last_match["semantic_place"]

    if name == "decompose_route_to_navigation_skills":
        raw_route = tool_args.get("route")
        if isinstance(raw_route, str):
            try:
                raw_route = json.loads(raw_route)
            except json.JSONDecodeError:
                raw_route = {}
        if not isinstance(raw_route, dict) or not raw_route.get("skill_plan"):
            raw_route = tool_memory.get("last_route") or {}
        if not raw_route:
            return {
                "tool": name,
                "ok": True,
                "result": {
                    "ok": False,
                    "message": "call match_gps_trace and then route_between_semantic_places successfully before decomposing",
                },
            }
        tool_args["route"] = raw_route
        if "matched_position" not in tool_args and tool_memory.get("last_matched_position") is not None:
            tool_args["matched_position"] = tool_memory["last_matched_position"]

    if name == "execute_navigation_skill":
        raw_skill = tool_args.get("skill")
        if not isinstance(raw_skill, dict) or not raw_skill.get("goal_pose"):
            pending_skills = tool_memory.get("pending_skills") or []
            if pending_skills:
                tool_args["skill"] = dict(pending_skills[0])
            else:
                return {
                    "tool": name,
                    "ok": True,
                    "result": {"accepted": False, "message": "no pending skills remain to execute"},
                }

    if name in {tool.name for tool in nav_tools.tool_specs()}:
        result = await nav_tools.run_tool(name, tool_args, nav_adapter)
    else:
        result = await valhalla_tools.run_tool(name, tool_args, valhalla_adapter)
    if name == "get_geo_pose_history" and result.get("trace_points"):
        tool_memory["last_geo_history"] = result
    if name == "match_gps_trace" and result.get("matched"):
        tool_memory["last_matched_position"] = result
    if name == "route_between_semantic_places" and result.get("skill_plan"):
        tool_memory["last_route"] = result
    if name == "execute_navigation_skill" and result.get("accepted") and tool_memory.get("pending_skills"):
        pending_skills = tool_memory["pending_skills"]
        executed_skill_id = result.get("skill_id")
        if pending_skills and pending_skills[0].get("skill_id") == executed_skill_id:
            pending_skills.pop(0)
    return {"tool": name, "ok": True, "result": result}


def _build_repair_hint(step_prefix: str, memory: dict[str, Any], stop_after_tool: str | None) -> str | None:
    pending_skills = memory.get("pending_skills") or []
    if pending_skills:
        return (
            "Do not stop. Continue by calling execute_navigation_skill for the next remaining skill. "
            "Only call get_navigation_status after all skills have been executed."
        )

    if stop_after_tool != "decompose_route_to_navigation_skills":
        return None

    if memory.get("last_geo_history") is None:
        return "Do not answer yet. Call get_geo_pose_history now."
    if memory.get("last_matched_position") is None:
        return (
            "Do not answer yet. Call match_gps_trace now using the geo history you already retrieved. "
            "Do not call route_between_semantic_places before matching."
        )
    if memory.get("last_route") is None:
        return (
            "Do not answer yet. Call route_between_semantic_places now with goal_name 'Graz Hauptbahnhof'. "
            "Use the matched start position from the previous tool result."
        )
    return "Do not answer yet. Call decompose_route_to_navigation_skills now using the last route."


def _run_llm_tool_loop(
    *,
    client: OllamaLLMClient,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    nav_adapter: InMemoryNavAdapter,
    valhalla_adapter: MockValhallaAdapter,
    transcript: list[dict[str, Any]],
    call_order: list[str],
    step_prefix: str,
    max_steps: int,
    stop_after_tool: str | None = None,
    tool_memory: dict[str, Any] | None = None,
) -> tuple[str, dict[str, Any] | None]:
    final_text = ""
    stop_payload: dict[str, Any] | None = None
    memory = tool_memory if tool_memory is not None else {}

    for step in range(max_steps):
        print(f"{step_prefix}_STEP {step + 1}", flush=True)
        decision = asyncio.run(client.complete(messages, tools))
        transcript.append(
            {
                "stage": step_prefix,
                "step": step + 1,
                "assistant_text": decision.text,
                "tool_calls": [{"name": call.name, "arguments": call.arguments} for call in decision.tool_calls],
            }
        )
        if not decision.tool_calls:
            final_text = decision.text or ""
            repair_hint = _build_repair_hint(step_prefix, memory, stop_after_tool)
            messages.append({"role": "assistant", "content": final_text})
            if repair_hint is not None and step + 1 < max_steps:
                transcript.append({"stage": step_prefix, "repair_hint": repair_hint})
                messages.append({"role": "user", "content": repair_hint})
                continue
            break

        assistant_tool_calls = []
        for idx, call in enumerate(decision.tool_calls, start=1):
            assistant_tool_calls.append(
                {
                    "id": f"{step_prefix.lower()}_call_{step + 1}_{idx}",
                    "type": "function",
                    "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                }
            )
        messages.append({"role": "assistant", "content": decision.text or "", "tool_calls": assistant_tool_calls})

        for call in decision.tool_calls:
            payload = asyncio.run(
                _dispatch_tool(
                    call.name,
                    call.arguments,
                    nav_adapter=nav_adapter,
                    valhalla_adapter=valhalla_adapter,
                    tool_memory=memory,
                )
            )
            print(f"{step_prefix}_TOOL {call.name}", flush=True)
            call_order.append(call.name)
            transcript.append(
                {
                    "stage": step_prefix,
                    "tool": call.name,
                    "arguments": call.arguments,
                    "result": payload["result"],
                }
            )
            messages.append({"role": "tool", "name": call.name, "content": json.dumps(payload["result"])})
            if stop_after_tool is not None and call.name == stop_after_tool:
                result_obj = payload["result"]
                has_skills = bool(result_obj.get("skills")) or int(result_obj.get("skill_count", 0)) > 0
                if has_skills:
                    stop_payload = result_obj
                    return final_text, stop_payload
    else:
        raise AssertionError(f"{step_prefix} did not finish within the step limit")

    return final_text, stop_payload


@pytest.mark.skipif(os.getenv("RUN_LIVE_OLLAMA") != "1", reason="live Ollama route test is opt-in")
def test_live_ollama_routes_graz_hauptplatz_to_hauptbahnhof_with_skill_execution():
    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
    client = OllamaLLMClient(base_url=base_url, model=model, timeout_s=180.0)

    state = MockNavState(
        MockNavConfig(
            step_time_sec=0.01,
            fail_prob=0.0,
            enable_failure_zones=False,
            default_pose=(0.0, 0.0, 0.0, "map"),
            mission_root="/tmp/unused",
        )
    )
    nav_adapter = InMemoryNavAdapter(state)
    valhalla_adapter = MockValhallaAdapter()

    transcript: list[dict[str, Any]] = []
    call_order: list[str] = []
    tool_memory: dict[str, Any] = {}
    final_text = ""
    plan_payload: dict[str, Any] | None = None

    state.start()
    try:
        planning_messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are a navigation planning assistant. "
                    "Use tools only. "
                    "Call get_geo_pose_history, then match_gps_trace, then route_between_semantic_places, "
                    "then decompose_route_to_navigation_skills. "
                    "Stop after the route has been decomposed into skills."
                ),
            },
            {
                "role": "user",
                "content": (
                    "The robot is currently around Grazer Hauptplatz and needs to go to Graz Hauptbahnhof. "
                    "Use the geo history and mocked Valhalla route, then decompose the route into navigation skills."
                ),
            },
        ]
        _, plan_payload = _run_llm_tool_loop(
            client=client,
            messages=planning_messages,
            tools=_build_openai_tools(
                {
                    "get_geo_pose_history",
                    "match_gps_trace",
                    "route_between_semantic_places",
                    "decompose_route_to_navigation_skills",
                }
            ),
            nav_adapter=nav_adapter,
            valhalla_adapter=valhalla_adapter,
            transcript=transcript,
            call_order=call_order,
            step_prefix="LIVE_ROUTE_PLAN",
            max_steps=8,
            stop_after_tool="decompose_route_to_navigation_skills",
            tool_memory=tool_memory,
        )
        if plan_payload is not None:
            tool_memory["pending_skills"] = [dict(skill) for skill in plan_payload["skills"]]

            execution_messages: list[dict[str, Any]] = [
                {
                    "role": "system",
                    "content": (
                        "You are a navigation execution assistant. "
                        "You already have a prepared skill plan. "
                        "Execute each listed skill exactly once and in order using execute_navigation_skill. "
                        "After all skills are executed, call get_navigation_status once and then summarize the result."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        "Execute this prepared skill plan in order:\n"
                        f"{json.dumps(plan_payload['skills'], indent=2)}"
                    ),
                },
            ]
            final_text, _ = _run_llm_tool_loop(
                client=client,
                messages=execution_messages,
                tools=_build_openai_tools({"execute_navigation_skill", "get_navigation_status", "get_robot_status"}),
                nav_adapter=nav_adapter,
                valhalla_adapter=valhalla_adapter,
                transcript=transcript,
                call_order=call_order,
                step_prefix="LIVE_ROUTE_EXEC",
                max_steps=8,
                tool_memory=tool_memory,
            )
    finally:
        state.stop()
        print("LIVE_ROUTE_CALL_ORDER:")
        print(json.dumps(call_order, indent=2))
        print("LIVE_ROUTE_TRANSCRIPT:")
        print(json.dumps(transcript, indent=2))
        print("LIVE_ROUTE_FINAL_TEXT:")
        print(final_text)

    assert plan_payload is not None, "expected a decomposed skill plan"
    for required in (
        "get_geo_pose_history",
        "match_gps_trace",
        "route_between_semantic_places",
        "decompose_route_to_navigation_skills",
        "execute_navigation_skill",
    ):
        assert required in call_order, f"expected tool {required} in call order {call_order}"

    geo_history_idx = call_order.index("get_geo_pose_history")
    match_idx = call_order.index("match_gps_trace")
    successful_route_idx = next(
        idx for idx, name in enumerate(call_order) if name == "route_between_semantic_places" and idx > match_idx
    )
    decompose_idx = next(
        idx for idx, name in enumerate(call_order) if name == "decompose_route_to_navigation_skills" and idx > successful_route_idx
    )

    assert geo_history_idx < match_idx
    assert match_idx < successful_route_idx
    assert successful_route_idx < decompose_idx
    assert call_order.count("execute_navigation_skill") >= 3
    assert final_text.strip(), "expected a final assistant summary"
    assert len(state.skill_execution_log) >= 3
    assert state.navigation_status()["state"] == "SUCCEEDED"
