from __future__ import annotations

from typing import Any

from ..mission_root import (
    active_mission_id,
    diff_summary,
    list_missions,
    parse_gpx_content,
    read_status,
    replan_mission,
    write_gpx_file,
    write_waypoints_as_gpx,
)
from ..models import ToolSpec
from ..safety import validate_mission_id


def tool_specs() -> list[ToolSpec]:
    return [
        ToolSpec(
            name="submit_gpx_mission",
            description="Write a GPX mission into missions/inbox while preserving the existing file contract",
            input_schema={
                "type": "object",
                "properties": {
                    "mission_id": {"type": "string"},
                    "gpx_content": {"type": "string"},
                    "waypoints": {"type": "array"},
                },
                "required": ["mission_id"],
            },
        ),
        ToolSpec(
            name="get_mission_status",
            description="Read and normalize missions/status/<mission_id>.json",
            input_schema={"type": "object", "properties": {"mission_id": {"type": "string"}}, "required": ["mission_id"]},
        ),
        ToolSpec(name="list_missions", description="List missions in inbox/archive/status", input_schema={"type": "object", "properties": {}}),
        ToolSpec(name="cancel_mission", description="Cancel the active mission if supported by the backend", input_schema={"type": "object", "properties": {}}),
        ToolSpec(
            name="replan_from_diff",
            description="Create a replan proposal from the current diff TIFF and archived mission",
            input_schema={"type": "object", "properties": {"mission_id": {"type": "string"}, "suffix": {"type": "string"}}},
        ),
        ToolSpec(name="get_diff_summary", description="Summarize mission_diff.tif", input_schema={"type": "object", "properties": {}}),
    ]


async def run_tool(
    name: str,
    arguments: dict[str, Any],
    mission_root_path: str,
    nav_adapter: Any,
    *,
    allow_override: bool = False,
) -> dict[str, Any]:
    if name == "submit_gpx_mission":
        mission_id = str(arguments["mission_id"])
        ok, reason = validate_mission_id(mission_id)
        if not ok:
            return {"accepted": False, "message": reason}
        active = active_mission_id(mission_root_path)
        if active and not allow_override:
            return {
                "accepted": False,
                "message": f"mission {active} is currently active; override disabled",
                "active_mission_id": active,
            }
        if "gpx_content" in arguments and arguments["gpx_content"]:
            target = write_gpx_file(mission_root_path, mission_id, str(arguments["gpx_content"]))
            parsed = parse_gpx_content(str(arguments["gpx_content"]), fallback_mission_id=mission_id)
        else:
            waypoints = arguments.get("waypoints", [])
            target = write_waypoints_as_gpx(mission_root_path, mission_id, waypoints)
            parsed = {"mission_id": mission_id, "waypoints": waypoints}
        return {
            "accepted": True,
            "mission_id": parsed["mission_id"],
            "path": str(target),
            "waypoint_count": len(parsed["waypoints"]),
        }
    if name == "get_mission_status":
        return read_status(mission_root_path, str(arguments["mission_id"]))
    if name == "list_missions":
        return list_missions(mission_root_path)
    if name == "cancel_mission":
        active = active_mission_id(mission_root_path)
        backend_result = await nav_adapter.cancel_mission()
        return {
            "cancel_requested": bool(active),
            "active_mission_id": active,
            "backend_result": backend_result,
            "requires_real_navstack_support": True,
            "message": "Mock backend can cancel missions, but the real navstack contract still needs a stable cancellation API.",
        }
    if name == "replan_from_diff":
        summary = diff_summary(mission_root_path)
        result = replan_mission(
            mission_root_path,
            arguments.get("mission_id"),
            suffix=arguments.get("suffix"),
        )
        result["diff_summary"] = summary
        return result
    if name == "get_diff_summary":
        return diff_summary(mission_root_path)
    raise KeyError(name)
