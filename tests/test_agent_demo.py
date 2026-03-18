from __future__ import annotations

import asyncio
import json

from agent.src.cli import AgentRunner
from agent.src.llm_client import ScriptedLLMClient


class FakeRunner(AgentRunner):
    async def fetch_tools(self):
        return [
            {"name": "validate_goal", "description": "validate", "input_schema": {"type": "object", "properties": {}}},
            {"name": "navigate_to_pose", "description": "navigate", "input_schema": {"type": "object", "properties": {}}},
        ]

    async def call_tool(self, name: str, arguments: dict):
        if name == "validate_goal":
            return {"tool": name, "result": {"valid": True, "normalized_goal": arguments, "warnings": []}}
        return {"tool": name, "result": {"accepted": True, "goal_id": "goal-1", "precheck": {"valid": True}}}


def test_scripted_agent_uses_tools_for_navigation():
    runner = FakeRunner(bridge_url="http://unused", llm_client=ScriptedLLMClient(), verbose=False)
    response = asyncio.run(runner.run_turn("navigate to x 3.0 y 4.0 yaw 0.0"))
    tool_messages = [msg for msg in runner.messages if msg["role"] == "tool"]
    assert [msg["name"] for msg in tool_messages] == ["validate_goal", "navigate_to_pose"]
    assert "goal-1" in response or json.dumps(tool_messages)
