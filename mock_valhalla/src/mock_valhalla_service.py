from __future__ import annotations

from typing import Any

from fastapi import FastAPI

from mcp_bridge.src.semantic_scenario import build_route, locate_point, match_trace, resolve_place_name


def create_app() -> FastAPI:
    app = FastAPI(title="mock_valhalla", version="0.1.0")

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {"status": "ok", "mode": "semantic_mock"}

    @app.post("/resolve_place")
    async def resolve_place(payload: dict[str, Any]) -> dict[str, Any]:
        query = str(payload["query"])
        resolved = resolve_place_name(query)
        if resolved is None:
            return {"resolved": False, "query": query, "message": "unknown place in mock Valhalla"}
        return resolved

    @app.post("/route")
    async def route(payload: dict[str, Any]) -> dict[str, Any]:
        return build_route(
            float(payload["start_lat"]),
            float(payload["start_lon"]),
            float(payload["goal_lat"]),
            float(payload["goal_lon"]),
            str(payload.get("costing", "auto")),
        )

    @app.post("/locate")
    async def locate(payload: dict[str, Any]) -> dict[str, Any]:
        best = locate_point(float(payload["lat"]), float(payload["lon"]), height_m=payload.get("height_m"))
        return {
            "nearest_edge": best["graph_node_id"],
            "road_name": best["road_name"],
            "confidence": best["confidence"],
            "matched_point": best,
        }

    @app.post("/trace_route")
    async def trace_route(payload: dict[str, Any]) -> dict[str, Any]:
        return match_trace(payload.get("trace_points", []))

    @app.post("/matrix")
    async def matrix(payload: dict[str, Any]) -> dict[str, Any]:
        points = payload.get("points", [])
        costing = str(payload.get("costing", "auto"))
        matrix: list[list[float]] = []
        for source in points:
            row: list[float] = []
            for target in points:
                row.append(
                    build_route(
                        float(source["lat"]),
                        float(source["lon"]),
                        float(target["lat"]),
                        float(target["lon"]),
                        costing,
                    )["duration_s"]
                )
            matrix.append(row)
        return {"count": len(points), "matrix": matrix}

    return app


app = create_app()
