from __future__ import annotations

from typing import Any

from ..models import ToolSpec
from ..safety import validate_lat_lon


def tool_specs() -> list[ToolSpec]:
    return [
        ToolSpec(
            name="resolve_place_name",
            description="Resolve a human place name to lat/lon/height and a semantic graph node",
            input_schema={
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        ),
        ToolSpec(
            name="route_between_points",
            description="Compute a route between two geographic points",
            input_schema={
                "type": "object",
                "properties": {
                    "start_lat": {"type": "number"},
                    "start_lon": {"type": "number"},
                    "goal_lat": {"type": "number"},
                    "goal_lon": {"type": "number"},
                    "costing": {"type": "string"},
                },
                "required": ["start_lat", "start_lon", "goal_lat", "goal_lon"],
            },
        ),
        ToolSpec(
            name="route_between_semantic_places",
            description="Compute a route between two semantic place names using Valhalla place resolution and routing",
            input_schema={
                "type": "object",
                "properties": {
                    "start_name": {"type": "string"},
                    "goal_name": {"type": "string"},
                    "costing": {"type": "string"},
                },
                "required": ["start_name", "goal_name"],
            },
        ),
        ToolSpec(
            name="locate_point_on_map",
            description="Locate a point on the map",
            input_schema={
                "type": "object",
                "properties": {"lat": {"type": "number"}, "lon": {"type": "number"}, "height_m": {"type": "number"}},
                "required": ["lat", "lon"],
            },
        ),
        ToolSpec(
            name="match_gps_trace",
            description="Map-match a GPS trace with optional height samples to find the semantic graph position",
            input_schema={
                "type": "object",
                "properties": {"trace_points": {"type": "array"}},
                "required": ["trace_points"],
            },
        ),
        ToolSpec(
            name="get_travel_time_matrix",
            description="Return a synthetic travel time matrix",
            input_schema={"type": "object", "properties": {"points": {"type": "array"}, "costing": {"type": "string"}}},
        ),
    ]


async def run_tool(name: str, arguments: dict[str, Any], valhalla_adapter: Any) -> dict[str, Any]:
    if name == "resolve_place_name":
        return await valhalla_adapter.resolve_place_name(arguments)
    if name == "route_between_points":
        for prefix in ("start", "goal"):
            valid, reason = validate_lat_lon(float(arguments[f"{prefix}_lat"]), float(arguments[f"{prefix}_lon"]))
            if not valid:
                return {"ok": False, "message": reason}
        return await valhalla_adapter.route_between_points(arguments)
    if name == "route_between_semantic_places":
        start = await valhalla_adapter.resolve_place_name({"query": str(arguments["start_name"])})
        goal = await valhalla_adapter.resolve_place_name({"query": str(arguments["goal_name"])})
        if not start.get("resolved"):
            return {"ok": False, "message": f"could not resolve start place: {arguments['start_name']}"}
        if not goal.get("resolved"):
            return {"ok": False, "message": f"could not resolve goal place: {arguments['goal_name']}"}
        return await valhalla_adapter.route_between_points(
            {
                "start_lat": start["lat"],
                "start_lon": start["lon"],
                "goal_lat": goal["lat"],
                "goal_lon": goal["lon"],
                "costing": arguments.get("costing", "pedestrian"),
            }
        )
    if name == "locate_point_on_map":
        valid, reason = validate_lat_lon(float(arguments["lat"]), float(arguments["lon"]))
        if not valid:
            return {"ok": False, "message": reason}
        return await valhalla_adapter.locate_point_on_map(arguments)
    if name == "match_gps_trace":
        return await valhalla_adapter.match_gps_trace(arguments)
    if name == "get_travel_time_matrix":
        return await valhalla_adapter.get_travel_time_matrix(arguments)
    raise KeyError(name)
