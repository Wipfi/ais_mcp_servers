from __future__ import annotations

from typing import Any

from ..models import ToolSpec
from ..semantic_scenario import decompose_route_to_navigation_skills
from ..safety import validate_pose_args


def tool_specs() -> list[ToolSpec]:
    return [
        ToolSpec(name="get_robot_status", description="Return compact robot status", input_schema={"type": "object", "properties": {}}),
        ToolSpec(
            name="get_geo_pose_history",
            description="Return recent lat/lon/height samples from the nav stack for map matching",
            input_schema={"type": "object", "properties": {}},
        ),
        ToolSpec(name="get_current_pose", description="Return current robot pose", input_schema={"type": "object", "properties": {}}),
        ToolSpec(
            name="validate_goal",
            description="Validate and normalize a navigation goal",
            input_schema={
                "type": "object",
                "properties": {
                    "x": {"type": "number"},
                    "y": {"type": "number"},
                    "yaw": {"type": "number"},
                    "frame_id": {"type": "string"},
                },
                "required": ["x", "y", "yaw", "frame_id"],
            },
        ),
        ToolSpec(
            name="navigate_to_pose",
            description="Validate and send a navigation goal",
            input_schema={
                "type": "object",
                "properties": {
                    "x": {"type": "number"},
                    "y": {"type": "number"},
                    "yaw": {"type": "number"},
                    "frame_id": {"type": "string"},
                    "planner_id": {"type": "string"},
                    "controller_id": {"type": "string"},
                    "behavior_tree": {"type": "string"},
                },
                "required": ["x", "y", "yaw", "frame_id"],
            },
        ),
        ToolSpec(name="cancel_navigation", description="Cancel the active navigation goal", input_schema={"type": "object", "properties": {}}),
        ToolSpec(name="get_navigation_status", description="Return the current navigation execution state", input_schema={"type": "object", "properties": {}}),
        ToolSpec(
            name="decompose_route_to_navigation_skills",
            description="Split a semantic route into executable navigation skills. Pass the entire route JSON as the route field.",
            input_schema={
                "type": "object",
                "properties": {
                    "route": {"type": "object"},
                    "matched_position": {"type": "object"},
                },
                "required": ["route"],
            },
        ),
        ToolSpec(
            name="execute_navigation_skill",
            description="Execute one navigation skill returned by decompose_route_to_navigation_skills. Pass one skill object as the skill field.",
            input_schema={
                "type": "object",
                "properties": {
                    "skill": {"type": "object"},
                },
                "required": ["skill"],
            },
        ),
        ToolSpec(
            name="compute_path",
            description="Compute a path to a pose",
            input_schema={
                "type": "object",
                "properties": {
                    "start": {"type": "object"},
                    "goal": {"type": "object"},
                    "frame_id": {"type": "string"},
                },
                "required": ["goal", "frame_id"],
            },
        ),
        ToolSpec(name="clear_local_costmap", description="Clear the local costmap", input_schema={"type": "object", "properties": {}}),
        ToolSpec(name="clear_global_costmap", description="Clear the global costmap", input_schema={"type": "object", "properties": {}}),
    ]


async def run_tool(name: str, arguments: dict[str, Any], nav_adapter: Any) -> dict[str, Any]:
    if name == "get_robot_status":
        return await nav_adapter.get_robot_status()
    if name == "get_geo_pose_history":
        return await nav_adapter.get_geo_pose_history()
    if name == "get_current_pose":
        return await nav_adapter.get_current_pose()
    if name == "validate_goal":
        return validate_pose_args(
            float(arguments["x"]),
            float(arguments["y"]),
            float(arguments.get("yaw", 0.0)),
            str(arguments.get("frame_id", "map")),
        )
    if name == "navigate_to_pose":
        precheck = validate_pose_args(
            float(arguments["x"]),
            float(arguments["y"]),
            float(arguments.get("yaw", 0.0)),
            str(arguments.get("frame_id", "map")),
        )
        if not precheck["valid"]:
            return {
                "accepted": False,
                "goal_id": None,
                "precheck": precheck,
                "message": precheck.get("reason", "goal validation failed"),
            }
        payload = dict(arguments)
        payload["precheck"] = precheck
        result = await nav_adapter.navigate_to_pose(payload)
        result.setdefault("precheck", precheck)
        return result
    if name == "cancel_navigation":
        return await nav_adapter.cancel_navigation()
    if name == "get_navigation_status":
        return await nav_adapter.get_navigation_status()
    if name == "decompose_route_to_navigation_skills":
        return decompose_route_to_navigation_skills(arguments["route"], arguments.get("matched_position"))
    if name == "execute_navigation_skill":
        return await nav_adapter.execute_navigation_skill(arguments)
    if name == "compute_path":
        return await nav_adapter.compute_path(arguments)
    if name == "clear_local_costmap":
        return await nav_adapter.clear_local_costmap()
    if name == "clear_global_costmap":
        return await nav_adapter.clear_global_costmap()
    raise KeyError(name)
