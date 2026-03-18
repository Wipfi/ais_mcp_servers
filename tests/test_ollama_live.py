from __future__ import annotations

import asyncio
import json
import os

import httpx
import pytest

from agent.src.llm_client import OllamaLLMClient


def _native_ollama_base(compat_base: str) -> str:
    base = compat_base.rstrip("/")
    if base.endswith("/v1"):
        return base[:-3]
    return base


def _resolve_live_model() -> tuple[str, str]:
    compat_base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/")
    native_base = _native_ollama_base(compat_base)
    try:
        response = httpx.get(f"{native_base}/api/tags", timeout=5.0)
        response.raise_for_status()
    except Exception as exc:  # pragma: no cover - external dependency
        pytest.fail(f"Ollama is not reachable at {native_base}: {exc}")

    models = response.json().get("models", [])
    if not models:
        pytest.fail(f"Ollama is reachable at {native_base}, but no local models are installed")

    requested = os.getenv("OLLAMA_MODEL")
    available_names = [model["name"] for model in models]
    if requested:
        if requested not in available_names:
            pytest.fail(f"Requested OLLAMA_MODEL={requested} is not installed. Available: {available_names}")
        return compat_base, requested
    return compat_base, available_names[0]


@pytest.mark.skipif(os.getenv("RUN_LIVE_OLLAMA") != "1", reason="live Ollama smoke test is opt-in")
def test_live_ollama_tool_call_and_followup():
    compat_base, model = _resolve_live_model()
    client = OllamaLLMClient(base_url=compat_base, model=model)

    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_robot_status",
                "description": "Return the robot status. Use this tool instead of answering from memory.",
                "parameters": {"type": "object", "properties": {}},
            },
        }
    ]
    messages = [
        {
            "role": "system",
            "content": "You must call the provided tool to answer robot status questions. Do not answer from memory.",
        },
        {
            "role": "user",
            "content": "What is the robot status? Call the tool.",
        },
    ]

    result = asyncio.run(client.complete(messages, tools))
    assert result.tool_calls, f"Model {model} did not emit a tool call"
    call = result.tool_calls[0]
    assert call.name == "get_robot_status"

    tool_payload = {
        "tool": "get_robot_status",
        "ok": True,
        "result": {
            "pose": {"x": 1.0, "y": 2.0, "yaw": 0.0, "frame_id": "map"},
            "nav_active": False,
            "backend_mode": "mock",
            "battery_percent": 87.0,
        },
    }
    follow_messages = messages + [
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": "live_call_1",
                    "type": "function",
                    "function": {
                        "name": call.name,
                        "arguments": json.dumps(call.arguments),
                    },
                }
            ],
        },
        {
            "role": "tool",
            "name": "get_robot_status",
            "content": json.dumps(tool_payload),
        },
    ]

    followup = asyncio.run(client.complete(follow_messages, tools))
    assert (followup.text or "").strip(), f"Model {model} returned no final text after tool result"
