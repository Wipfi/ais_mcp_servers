from __future__ import annotations

from math import hypot
from typing import Any


_BASE_POINTS: dict[str, dict[str, Any]] = {
    "grazer_hauptplatz_lower": {
        "display_name": "Grazer Hauptplatz",
        "aliases": ["grazer hauptplatz", "graz hauptplatz", "hauptplatz"],
        "lat": 47.0707,
        "lon": 15.4386,
        "height_m": 353.2,
        "level": 0,
        "road_name": "Hauptplatz",
        "graph_node_id": "hauptplatz_plaza_l0",
        "map_pose": {"x": 0.0, "y": 0.0, "yaw": 0.0, "frame_id": "map"},
    },
    "grazer_hauptplatz_arcade_upper": {
        "display_name": "Grazer Hauptplatz Arcade",
        "aliases": ["hauptplatz arcade", "hauptplatz upper"],
        "lat": 47.0707,
        "lon": 15.4386,
        "height_m": 358.4,
        "level": 1,
        "road_name": "Hauptplatz Arcade",
        "graph_node_id": "hauptplatz_arcade_l1",
        "map_pose": {"x": 0.1, "y": 0.2, "yaw": 0.0, "frame_id": "map"},
    },
    "annenstrasse_connector": {
        "display_name": "Annenstrasse Connector",
        "aliases": ["annenstrasse connector", "annenstrasse"],
        "lat": 47.0712,
        "lon": 15.4312,
        "height_m": 352.9,
        "level": 0,
        "road_name": "Annenstrasse",
        "graph_node_id": "annenstrasse_connector_l0",
        "map_pose": {"x": 4.0, "y": -0.4, "yaw": -0.08, "frame_id": "map"},
    },
    "europaplatz_entry": {
        "display_name": "Europaplatz Entry",
        "aliases": ["europaplatz entry", "europaplatz"],
        "lat": 47.0721,
        "lon": 15.4235,
        "height_m": 351.6,
        "level": 0,
        "road_name": "Europaplatz",
        "graph_node_id": "europaplatz_entry_l0",
        "map_pose": {"x": 8.2, "y": -1.0, "yaw": -0.14, "frame_id": "map"},
    },
    "graz_hauptbahnhof_forecourt": {
        "display_name": "Graz Hauptbahnhof",
        "aliases": ["graz hauptbahnhof", "hauptbahnhof", "graz main station", "graz central station"],
        "lat": 47.0728,
        "lon": 15.4211,
        "height_m": 351.0,
        "level": 0,
        "road_name": "Europaplatz",
        "graph_node_id": "graz_hbf_forecourt_l0",
        "map_pose": {"x": 12.0, "y": -1.6, "yaw": -0.32, "frame_id": "map"},
    },
    "graz_hauptbahnhof_upper_concourse": {
        "display_name": "Graz Hauptbahnhof Upper Concourse",
        "aliases": ["hauptbahnhof upper", "graz hauptbahnhof upper", "upper concourse"],
        "lat": 47.0728,
        "lon": 15.4211,
        "height_m": 357.8,
        "level": 1,
        "road_name": "Station Concourse",
        "graph_node_id": "graz_hbf_concourse_l1",
        "map_pose": {"x": 12.4, "y": -1.1, "yaw": -0.2, "frame_id": "map"},
    },
    "depot": {
        "display_name": "Depot",
        "aliases": ["depot"],
        "lat": 48.2082,
        "lon": 16.3738,
        "height_m": 171.0,
        "level": 0,
        "road_name": "Depot Ring",
        "graph_node_id": "depot_l0",
        "map_pose": {"x": 0.0, "y": 0.0, "yaw": 0.0, "frame_id": "map"},
    },
    "yard": {
        "display_name": "Yard",
        "aliases": ["yard"],
        "lat": 48.2096,
        "lon": 16.3761,
        "height_m": 171.5,
        "level": 0,
        "road_name": "Logistics Lane",
        "graph_node_id": "yard_l0",
        "map_pose": {"x": 1.0, "y": 0.5, "yaw": 0.0, "frame_id": "map"},
    },
    "field_a": {
        "display_name": "Field A",
        "aliases": ["field a", "field_a"],
        "lat": 48.2124,
        "lon": 16.3811,
        "height_m": 172.0,
        "level": 0,
        "road_name": "Field Access A",
        "graph_node_id": "field_a_l0",
        "map_pose": {"x": 4.5, "y": 2.0, "yaw": 0.0, "frame_id": "map"},
    },
    "field_b": {
        "display_name": "Field B",
        "aliases": ["field b", "field_b"],
        "lat": 48.2152,
        "lon": 16.3868,
        "height_m": 172.0,
        "level": 0,
        "road_name": "Field Access B",
        "graph_node_id": "field_b_l0",
        "map_pose": {"x": 7.0, "y": 3.0, "yaw": 0.0, "frame_id": "map"},
    },
}

_PREDEFINED_ROUTE_SKILLS: dict[tuple[str, str], list[dict[str, Any]]] = {
    (
        "grazer_hauptplatz_lower",
        "graz_hauptbahnhof_forecourt",
    ): [
        {
            "skill_id": "leave_hauptplatz",
            "skill_type": "leave_plaza",
            "semantic_label": "Leave Grazer Hauptplatz",
            "instruction": "Leave Grazer Hauptplatz and enter the Annenstrasse connector.",
            "target_place": "annenstrasse_connector",
        },
        {
            "skill_id": "follow_annenstrasse",
            "skill_type": "follow_corridor",
            "semantic_label": "Follow the Annenstrasse corridor",
            "instruction": "Follow the main corridor toward Europaplatz.",
            "target_place": "europaplatz_entry",
        },
        {
            "skill_id": "approach_hauptbahnhof",
            "skill_type": "approach_goal",
            "semantic_label": "Approach Graz Hauptbahnhof",
            "instruction": "Approach the Graz Hauptbahnhof forecourt.",
            "target_place": "graz_hauptbahnhof_forecourt",
        },
    ],
}
_PREDEFINED_ROUTE_SKILLS[("graz_hauptbahnhof_forecourt", "grazer_hauptplatz_lower")] = [
    {
        "skill_id": "leave_hauptbahnhof",
        "skill_type": "leave_station",
        "semantic_label": "Leave Graz Hauptbahnhof",
        "instruction": "Leave the station forecourt and head toward Europaplatz.",
        "target_place": "europaplatz_entry",
    },
    {
        "skill_id": "follow_annenstrasse_reverse",
        "skill_type": "follow_corridor",
        "semantic_label": "Follow Annenstrasse back to the center",
        "instruction": "Follow the corridor back toward the main square.",
        "target_place": "annenstrasse_connector",
    },
    {
        "skill_id": "enter_hauptplatz",
        "skill_type": "enter_plaza",
        "semantic_label": "Enter Grazer Hauptplatz",
        "instruction": "Return to the Grazer Hauptplatz plaza area.",
        "target_place": "grazer_hauptplatz_lower",
    },
]

_ALIASES: dict[str, str] = {}
for _key, _point in _BASE_POINTS.items():
    _ALIASES[_key] = _key
    _ALIASES[_point["display_name"].strip().lower()] = _key
    for _alias in _point["aliases"]:
        _ALIASES[_alias.strip().lower()] = _key


def _distance_score(lat: float, lon: float, point: dict[str, Any], *, height_m: float | None = None) -> float:
    horizontal_m = hypot((lat - point["lat"]) * 111_000.0, (lon - point["lon"]) * 75_000.0)
    if height_m is None:
        return horizontal_m
    return horizontal_m + abs(height_m - point["height_m"]) * 4.0


def point_summary(key: str) -> dict[str, Any]:
    point = _BASE_POINTS[key]
    return {
        "canonical_name": key,
        "display_name": point["display_name"],
        "lat": point["lat"],
        "lon": point["lon"],
        "height_m": point["height_m"],
        "level": point["level"],
        "road_name": point["road_name"],
        "graph_node_id": point["graph_node_id"],
        "map_pose": dict(point["map_pose"]),
    }


def resolve_place_name(name: str) -> dict[str, Any] | None:
    key = _ALIASES.get(name.strip().lower())
    if key is None:
        return None
    result = point_summary(key)
    result["query"] = name
    result["resolved"] = True
    return result


def default_robot_geo_history() -> list[dict[str, Any]]:
    return [
        {"lat": 47.07066, "lon": 15.43854, "height_m": 353.1, "timestamp": 1_710_000_000.0, "level_hint": 0},
        {"lat": 47.07068, "lon": 15.43857, "height_m": 353.2, "timestamp": 1_710_000_001.0, "level_hint": 0},
        {"lat": 47.07070, "lon": 15.43860, "height_m": 353.2, "timestamp": 1_710_000_002.0, "level_hint": 0},
        {"lat": 47.07071, "lon": 15.43863, "height_m": 353.3, "timestamp": 1_710_000_003.0, "level_hint": 0},
        {"lat": 47.07073, "lon": 15.43866, "height_m": 353.2, "timestamp": 1_710_000_004.0, "level_hint": 0},
    ]


def locate_point(lat: float, lon: float, *, height_m: float | None = None) -> dict[str, Any]:
    best_key = min(_BASE_POINTS, key=lambda key: _distance_score(lat, lon, _BASE_POINTS[key], height_m=height_m))
    score = _distance_score(lat, lon, _BASE_POINTS[best_key], height_m=height_m)
    result = point_summary(best_key)
    result["confidence"] = round(max(0.51, 1.0 - score / 250.0), 3)
    return result


def match_trace(trace_points: list[dict[str, Any]]) -> dict[str, Any]:
    if not trace_points:
        return {"matched": False, "confidence": 0.0, "message": "no trace points provided"}
    avg_lat = sum(float(point["lat"]) for point in trace_points) / len(trace_points)
    avg_lon = sum(float(point["lon"]) for point in trace_points) / len(trace_points)
    heights = [float(point["height_m"]) for point in trace_points if "height_m" in point]
    avg_height = sum(heights) / len(heights) if heights else None
    matched = locate_point(avg_lat, avg_lon, height_m=avg_height)
    return {
        "matched": True,
        "confidence": matched["confidence"],
        "matched_route_summary": f"Matched {len(trace_points)} samples to {matched['display_name']}",
        "semantic_place": matched["display_name"],
        "canonical_name": matched["canonical_name"],
        "road_names": [matched["road_name"]],
        "average_height_m": round(avg_height, 3) if avg_height is not None else None,
        "matched_point": matched,
    }


def _route_distance_km(geometry: list[dict[str, float]]) -> float:
    total = 0.0
    for left, right in zip(geometry, geometry[1:]):
        total += hypot((right["lat"] - left["lat"]) * 111.0, (right["lon"] - left["lon"]) * 75.0)
    return round(total, 3)


def _make_skill_entry(skill: dict[str, Any]) -> dict[str, Any]:
    target = point_summary(skill["target_place"])
    return {
        "skill_id": skill["skill_id"],
        "skill_type": skill["skill_type"],
        "semantic_label": skill["semantic_label"],
        "instruction": skill["instruction"],
        "goal_pose": dict(target["map_pose"]),
        "goal_place": target,
        "level": target["level"],
    }


def _build_predefined_route(start_key: str, goal_key: str, costing: str) -> dict[str, Any]:
    skills = [_make_skill_entry(skill) for skill in _PREDEFINED_ROUTE_SKILLS[(start_key, goal_key)]]
    geometry = [point_summary(start_key)] + [skill["goal_place"] for skill in skills]
    compact_geometry = [{"lat": point["lat"], "lon": point["lon"]} for point in geometry]
    distance_km = _route_distance_km(compact_geometry)
    speed_kmh = 6.0 if costing == "pedestrian" else 10.0
    duration_s = round((distance_km / max(speed_kmh, 1e-6)) * 3600.0, 1)
    return {
        "distance_km": distance_km,
        "duration_s": duration_s,
        "costing": costing,
        "start": point_summary(start_key),
        "goal": point_summary(goal_key),
        "maneuvers": [
            {
                "instruction": skill["instruction"],
                "skill_type": skill["skill_type"],
                "semantic_label": skill["semantic_label"],
                "target_place": skill["goal_place"]["display_name"],
            }
            for skill in skills
        ],
        "geometry": compact_geometry,
        "skill_plan": skills,
    }


def build_route(start_lat: float, start_lon: float, goal_lat: float, goal_lon: float, costing: str) -> dict[str, Any]:
    start = locate_point(start_lat, start_lon)
    goal = locate_point(goal_lat, goal_lon)
    route_key = (start["canonical_name"], goal["canonical_name"])
    if route_key in _PREDEFINED_ROUTE_SKILLS:
        return _build_predefined_route(route_key[0], route_key[1], costing)

    distance_km = round(hypot(goal_lat - start_lat, goal_lon - start_lon) * 111.0, 3)
    speed_kmh = 12.0 if costing == "pedestrian" else 30.0
    duration_s = round((distance_km / max(speed_kmh, 1e-6)) * 3600.0, 1)
    return {
        "distance_km": distance_km,
        "duration_s": duration_s,
        "costing": costing,
        "start": start,
        "goal": goal,
        "maneuvers": [
            {"instruction": "Head to the synthetic mid-point", "distance_km": round(distance_km / 2, 3)},
            {"instruction": "Continue to the destination", "distance_km": round(distance_km / 2, 3)},
        ],
        "geometry": [
            {"lat": start_lat, "lon": start_lon},
            {"lat": (start_lat + goal_lat) / 2, "lon": (start_lon + goal_lon) / 2},
            {"lat": goal_lat, "lon": goal_lon},
        ],
        "skill_plan": [
            {
                "skill_id": "generic_goal_approach",
                "skill_type": "navigate_to_pose",
                "semantic_label": f"Navigate to {goal['display_name']}",
                "instruction": f"Drive to {goal['display_name']}.",
                "goal_pose": dict(goal["map_pose"]),
                "goal_place": goal,
                "level": goal["level"],
            }
        ],
    }


def decompose_route_to_navigation_skills(route: dict[str, Any], matched_position: dict[str, Any] | None = None) -> dict[str, Any]:
    skills = [dict(skill) for skill in route.get("skill_plan", [])]
    return {
        "start_semantic_place": (matched_position or {}).get("semantic_place") or route.get("start", {}).get("display_name"),
        "goal_semantic_place": route.get("goal", {}).get("display_name"),
        "skills": skills,
        "skill_count": len(skills),
        "message": f"Prepared {len(skills)} navigation skills from the route.",
    }
