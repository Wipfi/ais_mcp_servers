from __future__ import annotations

from typing import Any

import httpx

from .valhalla_adapter_base import ValhallaAdapterBase


class HttpValhallaAdapter(ValhallaAdapterBase):
    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(f"{self._base_url}{path}", json=payload)
            response.raise_for_status()
            return response.json()

    async def route_between_points(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post("/route", payload)

    async def resolve_place_name(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post("/resolve_place", payload)

    async def locate_point_on_map(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post("/locate", payload)

    async def match_gps_trace(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post("/trace_route", payload)

    async def get_travel_time_matrix(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post("/matrix", payload)
