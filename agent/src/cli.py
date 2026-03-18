from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import httpx

from .llm_client import BaseLLMClient, LLMResult
from .prompts import SYSTEM_PROMPT


@dataclass(slots=True)
class AgentRunner:
    bridge_url: str
    llm_client: BaseLLMClient
    verbose: bool = True
    messages: list[dict[str, Any]] = field(init=False)

    def __post_init__(self) -> None:
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    async def fetch_tools(self) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{self.bridge_url.rstrip('/')}/tools")
            response.raise_for_status()
            return response.json()["tools"]

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{self.bridge_url.rstrip('/')}/tools/{name}", json={"arguments": arguments})
            response.raise_for_status()
            return response.json()

    async def run_turn(self, user_input: str, *, max_steps: int = 4) -> str:
        self.messages.append({"role": "user", "content": user_input})
        tools = await self.fetch_tools()
        openai_tools = [self._to_openai_tool(tool) for tool in tools]

        final_text = ""
        for _ in range(max_steps):
            decision: LLMResult = await self.llm_client.complete(self.messages, openai_tools)
            if not decision.tool_calls:
                final_text = decision.text or ""
                self.messages.append({"role": "assistant", "content": final_text})
                break

            assistant_tool_calls = []
            for idx, call in enumerate(decision.tool_calls, start=1):
                assistant_tool_calls.append(
                    {
                        "id": f"call_{idx}",
                        "type": "function",
                        "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                    }
                )
            self.messages.append({"role": "assistant", "content": decision.text or "", "tool_calls": assistant_tool_calls})
            for call in decision.tool_calls:
                if self.verbose:
                    print(f"[tool] {call.name}", flush=True)
                    print(json.dumps(call.arguments, indent=2, sort_keys=True), flush=True)
                result = await self.call_tool(call.name, call.arguments)
                if self.verbose:
                    print("[tool_result]", flush=True)
                    print(json.dumps(result, indent=2, sort_keys=True), flush=True)
                self.messages.append({"role": "tool", "name": call.name, "content": json.dumps(result)})
        return final_text

    @staticmethod
    def _to_openai_tool(tool: dict[str, Any]) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool["description"],
                "parameters": tool.get("input_schema", {"type": "object", "properties": {}}),
            },
        }


async def chat_loop(runner: AgentRunner) -> None:
    print("Type 'exit' or 'quit' to leave.", flush=True)
    while True:
        user_input = input("> ").strip()
        if user_input.lower() in {"exit", "quit"}:
            return
        response = await runner.run_turn(user_input)
        if response:
            print(f"[assistant] {response}", flush=True)
