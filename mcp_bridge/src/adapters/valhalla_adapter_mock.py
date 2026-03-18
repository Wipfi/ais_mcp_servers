from __future__ import annotations

from typing import Any

from ..semantic_scenario import build_route, locate_point, match_trace, resolve_place_name
from .valhalla_adapter_base import ValhallaAdapterBase


class MockValhallaAdapter(ValhallaAdapterBase):
    async def route_between_points(self, payload: dict[str, Any]) -> dict[str, Any]:
        return build_route(
            float(payload["start_lat"]),
            float(payload["start_lon"]),
            float(payload["goal_lat"]),
            float(payload["goal_lon"]),
            str(payload.get("costing", "auto")),
        )

    async def resolve_place_name(self, payload: dict[str, Any]) -> dict[str, Any]:
        query = str(payload["query"])
        resolved = resolve_place_name(query)
        if resolved is None:
            return {"resolved": False, "query": query, "message": "unknown place in mock Valhalla"}
        return resolved

    async def locate_point_on_map(self, payload: dict[str, Any]) -> dict[str, Any]:
        located = locate_point(float(payload["lat"]), float(payload["lon"]), height_m=payload.get("height_m"))
        return {
            "nearest_edge": located["graph_node_id"],
            "road_name": located["road_name"],
            "confidence": located["confidence"],
            "matched_point": located,
        }

    async def match_gps_trace(self, payload: dict[str, Any]) -> dict[str, Any]:
        return match_trace(payload.get("trace_points", []))

    async def get_travel_time_matrix(self, payload: dict[str, Any]) -> dict[str, Any]:
        points = payload.get("points", [])
        matrix: list[list[float]] = []
        for source in points:
            row = []
            for target in points:
                row.append(
                    round(
                        build_route(
                            source["lat"],
                            source["lon"],
                            target["lat"],
                            target["lon"],
                            payload.get("costing", "auto"),
                        )["duration_s"],
                        1,
                    )
                )
            matrix.append(row)
        return {"matrix": matrix, "count": len(points)}
