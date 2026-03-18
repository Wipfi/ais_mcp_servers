from __future__ import annotations

import asyncio

from mcp_bridge.src.mission_root import mission_paths, write_status
from mcp_bridge.src.tools import mission_tools, nav_tools, valhalla_tools
from mcp_bridge.src.adapters.valhalla_adapter_mock import MockValhallaAdapter


class FakeNavAdapter:
    async def get_robot_status(self):
        return {"pose": {"x": 1.0, "y": 2.0, "yaw": 0.0, "frame_id": "map"}, "backend_mode": "mock"}

    async def get_geo_pose_history(self):
        return {"trace_points": [{"lat": 47.0707, "lon": 15.4386, "height_m": 353.2}], "sample_count": 1}

    async def get_current_pose(self):
        return {"x": 1.0, "y": 2.0, "yaw": 0.0, "frame_id": "map"}

    async def validate_goal(self, payload):
        return {"valid": True, "normalized_goal": payload, "warnings": []}

    async def navigate_to_pose(self, payload):
        return {"accepted": True, "goal_id": "goal-1", "precheck": payload.get("precheck", {})}

    async def cancel_navigation(self):
        return {"cancelled": True}

    async def get_navigation_status(self):
        return {"state": "IDLE"}

    async def compute_path(self, payload):
        return {"path_found": True, "path_length_m": 1.23, "estimated_duration_s": 2.46}

    async def clear_local_costmap(self):
        return {"cleared": True}

    async def clear_global_costmap(self):
        return {"cleared": True}

    async def execute_navigation_skill(self, payload):
        return {"accepted": True, "skill_id": payload["skill"]["skill_id"], "navigation": {"state": "SUCCEEDED"}}

    async def cancel_mission(self):
        return {"cancelled": True}


def test_nav_and_mission_tools(tmp_path):
    mission_root = tmp_path / "missions"
    mission_paths(mission_root)
    write_status(
        mission_root,
        "demo_tool",
        {
            "mission_id": "demo_tool",
            "state": "FAILED",
            "current_task": "wp0",
            "current_task_type": "waypoint",
            "current_task_class": 0,
            "error_code": "MOCK",
            "error_msg": "failed",
        },
    )
    adapter = FakeNavAdapter()

    validate_result = asyncio.run(nav_tools.run_tool("validate_goal", {"x": 2.0, "y": 3.0, "yaw": 0.0, "frame_id": "map"}, adapter))
    assert validate_result["valid"] is True

    submit_result = asyncio.run(
        mission_tools.run_tool(
            "submit_gpx_mission",
            {
                "mission_id": "demo_tool",
                "waypoints": [{"name": "wp0", "lat": 48.2082, "lon": 16.3738, "class": 0}],
            },
            str(mission_root),
            adapter,
        )
    )
    assert submit_result["accepted"] is True

    status_result = asyncio.run(mission_tools.run_tool("get_mission_status", {"mission_id": "demo_tool"}, str(mission_root), adapter))
    assert status_result["mission_id"] == "demo_tool"

    route_result = asyncio.run(
        valhalla_tools.run_tool(
            "route_between_points",
            {"start_lat": 48.2082, "start_lon": 16.3738, "goal_lat": 48.2124, "goal_lon": 16.3811, "costing": "auto"},
            MockValhallaAdapter(),
        )
    )
    assert route_result["distance_km"] > 0.0

    semantic_route_result = asyncio.run(
        valhalla_tools.run_tool(
            "route_between_semantic_places",
            {"start_name": "Grazer Hauptplatz", "goal_name": "Graz Hauptbahnhof", "costing": "pedestrian"},
            MockValhallaAdapter(),
        )
    )
    assert semantic_route_result["goal"]["display_name"] == "Graz Hauptbahnhof"

    place_result = asyncio.run(
        valhalla_tools.run_tool(
            "resolve_place_name",
            {"query": "Graz Hauptbahnhof"},
            MockValhallaAdapter(),
        )
    )
    assert place_result["resolved"] is True

    skill_plan = asyncio.run(
        nav_tools.run_tool(
            "decompose_route_to_navigation_skills",
            {
                "route": {
                    "goal": {"display_name": "Graz Hauptbahnhof"},
                    "skill_plan": [
                        {
                            "skill_id": "approach_hauptbahnhof",
                            "skill_type": "approach_goal",
                            "semantic_label": "Approach Graz Hauptbahnhof",
                            "goal_pose": {"x": 12.0, "y": -1.6, "yaw": -0.32, "frame_id": "map"},
                            "goal_place": {"display_name": "Graz Hauptbahnhof"},
                        }
                    ],
                },
                "matched_position": {"semantic_place": "Grazer Hauptplatz"},
            },
            adapter,
        )
    )
    assert skill_plan["skill_count"] == 1
