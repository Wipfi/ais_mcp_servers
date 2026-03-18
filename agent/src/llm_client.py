from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Sequence

import httpx


@dataclass(slots=True)
class ToolDecision:
    name: str
    arguments: dict[str, Any]


@dataclass(slots=True)
class LLMResult:
    text: str | None
    tool_calls: list[ToolDecision]


class BaseLLMClient:
    async def complete(self, messages: Sequence[dict[str, Any]], tools: Sequence[dict[str, Any]]) -> LLMResult:
        raise NotImplementedError


class OpenAICompatibleLLMClient(BaseLLMClient):
    def __init__(self, *, base_url: str, model: str, api_key: str | None = None, timeout_s: float = 60.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout_s = timeout_s

    async def complete(self, messages: Sequence[dict[str, Any]], tools: Sequence[dict[str, Any]]) -> LLMResult:
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.model,
            "messages": list(messages),
            "tools": tools,
            "tool_choice": "auto",
            "temperature": 0.1,
        }
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            response = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        message = data["choices"][0]["message"]
        tool_calls = []
        for tool_call in message.get("tool_calls", []):
            raw_args = tool_call.get("function", {}).get("arguments", "{}")
            parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            tool_calls.append(ToolDecision(name=tool_call["function"]["name"], arguments=parsed_args))
        return LLMResult(text=message.get("content"), tool_calls=tool_calls)


class OpenAILLMClient(OpenAICompatibleLLMClient):
    pass


class OllamaLLMClient(OpenAICompatibleLLMClient):
    pass


class ScriptedLLMClient(BaseLLMClient):
    NAMED_POINTS = {
        "depot": {"lat": 48.2082, "lon": 16.3738},
        "yard": {"lat": 48.2096, "lon": 16.3761},
        "field a": {"lat": 48.2124, "lon": 16.3811},
        "field b": {"lat": 48.2152, "lon": 16.3868},
    }

    DEMO_WAYPOINTS = [
        {"name": "demo_wp_0", "lat": 48.2082, "lon": 16.3738, "class": 0},
        {"name": "demo_wp_1", "lat": 48.2098, "lon": 16.3768, "class": 1},
        {"name": "demo_wp_2", "lat": 48.2126, "lon": 16.3815, "class": 2},
    ]

    async def complete(self, messages: Sequence[dict[str, Any]], tools: Sequence[dict[str, Any]]) -> LLMResult:
        _ = tools
        last_user = next((msg["content"] for msg in reversed(messages) if msg["role"] == "user"), "")
        trailing_tools = [msg for msg in reversed(messages) if msg["role"] == "tool"]
        latest_tool = trailing_tools[0] if trailing_tools else None

        if latest_tool and latest_tool.get("name") == "validate_goal" and "navigate" in last_user.lower():
            coords = self._extract_xy(last_user)
            if coords is not None:
                x, y = coords
                yaw = self._extract_yaw(last_user)
                return LLMResult(text=None, tool_calls=[ToolDecision("navigate_to_pose", {"x": x, "y": y, "yaw": yaw, "frame_id": "map"})])

        if latest_tool and latest_tool.get("name") == "submit_gpx_mission":
            tool_result = json.loads(str(latest_tool["content"]))
            mission_id = tool_result.get("result", {}).get("mission_id", "demo_mission")
            return LLMResult(text=None, tool_calls=[ToolDecision("get_mission_status", {"mission_id": mission_id})])

        if latest_tool and latest_tool.get("name") == "get_diff_summary" and "replan" in last_user.lower():
            return LLMResult(text=None, tool_calls=[ToolDecision("replan_from_diff", {})])

        if latest_tool:
            return LLMResult(text=self._summarize_tool(latest_tool), tool_calls=[])

        lowered = last_user.lower()
        if "where are you" in lowered or "robot status" in lowered:
            return LLMResult(text=None, tool_calls=[ToolDecision("get_robot_status", {})])
        if "navigate" in lowered:
            coords = self._extract_xy(last_user)
            if coords is None:
                return LLMResult(text="I need explicit x and y coordinates, for example: navigate to x 3.0 y 4.0", tool_calls=[])
            x, y = coords
            yaw = self._extract_yaw(last_user)
            return LLMResult(text=None, tool_calls=[ToolDecision("validate_goal", {"x": x, "y": y, "yaw": yaw, "frame_id": "map"})])
        if "route" in lowered:
            route_args = self._extract_route_points(lowered)
            if route_args is None:
                return LLMResult(text="I need either named places such as depot/field a or explicit start/goal lat lon values.", tool_calls=[])
            return LLMResult(text=None, tool_calls=[ToolDecision("route_between_points", route_args)])
        if "submit" in lowered and "mission" in lowered:
            return LLMResult(
                text=None,
                tool_calls=[
                    ToolDecision(
                        "submit_gpx_mission",
                        {
                            "mission_id": "demo_mission",
                            "waypoints": self.DEMO_WAYPOINTS,
                        },
                    )
                ],
            )
        if "cancel" in lowered and "mission" in lowered:
            return LLMResult(text=None, tool_calls=[ToolDecision("cancel_mission", {})])
        if "cancel" in lowered and "navigation" in lowered:
            return LLMResult(text=None, tool_calls=[ToolDecision("cancel_navigation", {})])
        if "diff" in lowered:
            return LLMResult(text=None, tool_calls=[ToolDecision("get_diff_summary", {})])
        if "replan" in lowered:
            return LLMResult(text=None, tool_calls=[ToolDecision("get_diff_summary", {})])
        if "mission status" in lowered:
            mission_id = self._extract_mission_id(lowered) or "demo_mission"
            return LLMResult(text=None, tool_calls=[ToolDecision("get_mission_status", {"mission_id": mission_id})])
        return LLMResult(text="I did not find a matching scripted intent. Try a status, navigate, route, mission submit, cancel, or replan request.", tool_calls=[])

    def _extract_xy(self, text: str) -> tuple[float, float] | None:
        match = re.search(r"x\s*([-\d.]+)\s*y\s*([-\d.]+)", text, flags=re.IGNORECASE)
        if not match:
            return None
        return float(match.group(1)), float(match.group(2))

    def _extract_yaw(self, text: str) -> float:
        match = re.search(r"yaw\s*([-\d.]+)", text, flags=re.IGNORECASE)
        return float(match.group(1)) if match else 0.0

    def _extract_mission_id(self, text: str) -> str | None:
        match = re.search(r"mission(?:_id)?\s*[:=]?\s*([A-Za-z0-9_.-]+)", text, flags=re.IGNORECASE)
        return match.group(1) if match else None

    def _extract_route_points(self, text: str) -> dict[str, Any] | None:
        for start_name, start_point in self.NAMED_POINTS.items():
            if f"from {start_name}" not in text:
                continue
            for goal_name, goal_point in self.NAMED_POINTS.items():
                if f"to {goal_name}" in text:
                    return {
                        "start_lat": start_point["lat"],
                        "start_lon": start_point["lon"],
                        "goal_lat": goal_point["lat"],
                        "goal_lon": goal_point["lon"],
                        "costing": "auto",
                    }
        match = re.search(
            r"start lat\s*([-\d.]+)\s*lon\s*([-\d.]+).*goal lat\s*([-\d.]+)\s*lon\s*([-\d.]+)",
            text,
            flags=re.IGNORECASE,
        )
        if not match:
            return None
        return {
            "start_lat": float(match.group(1)),
            "start_lon": float(match.group(2)),
            "goal_lat": float(match.group(3)),
            "goal_lon": float(match.group(4)),
            "costing": "auto",
        }

    def _summarize_tool(self, tool_message: dict[str, Any]) -> str:
        try:
            payload = json.loads(str(tool_message["content"]))
        except json.JSONDecodeError:
            return str(tool_message["content"])
        result = payload.get("result", payload)
        name = tool_message.get("name")
        if name == "get_robot_status":
            pose = result.get("pose", {})
            return f"The robot is at x={pose.get('x')}, y={pose.get('y')} in frame {pose.get('frame_id')}."
        if name == "route_between_points":
            return f"The route is {result.get('distance_km')} km and takes about {result.get('duration_s')} seconds."
        if name == "submit_gpx_mission":
            return f"Mission {result.get('mission_id')} was submitted to {result.get('path')}."
        if name == "get_mission_status":
            return f"Mission {result.get('mission_id')} is in state {result.get('state')}."
        if name in {"navigate_to_pose", "validate_goal", "cancel_navigation", "cancel_mission", "get_diff_summary", "replan_from_diff"}:
            return json.dumps(result, indent=2, sort_keys=True)
        return json.dumps(result, indent=2, sort_keys=True)
