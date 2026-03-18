from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ValhallaAdapterBase(ABC):
    @abstractmethod
    async def route_between_points(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def resolve_place_name(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def locate_point_on_map(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def match_gps_trace(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def get_travel_time_matrix(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError
