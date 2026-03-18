from __future__ import annotations

from typing import Any

import httpx

from .nav_adapter_base import NavAdapterBase


class MockNavAdapter(NavAdapterBase):
    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    async def _get(self, path: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{self._base_url}{path}")
            response.raise_for_status()
            return response.json()

    async def _post(self, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(f"{self._base_url}{path}", json=payload or {})
            response.raise_for_status()
            return response.json()

    async def get_robot_status(self) -> dict[str, Any]:
        return await self._get("/status")

    async def get_geo_pose_history(self) -> dict[str, Any]:
        return await self._get("/geo/history")

    async def get_current_pose(self) -> dict[str, Any]:
        return await self._get("/pose")

    async def validate_goal(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post("/validate_goal", payload)

    async def navigate_to_pose(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post("/navigate", payload)

    async def cancel_navigation(self) -> dict[str, Any]:
        return await self._post("/cancel")

    async def get_navigation_status(self) -> dict[str, Any]:
        return await self._get("/navigation/status")

    async def compute_path(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post("/compute_path", payload)

    async def clear_local_costmap(self) -> dict[str, Any]:
        return await self._post("/costmap/clear/local")

    async def clear_global_costmap(self) -> dict[str, Any]:
        return await self._post("/costmap/clear/global")

    async def execute_navigation_skill(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post("/skills/execute", payload)

    async def cancel_mission(self) -> dict[str, Any]:
        return await self._post("/mission/cancel")
