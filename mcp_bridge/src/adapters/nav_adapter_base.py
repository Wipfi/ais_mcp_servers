from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class NavAdapterBase(ABC):
    @abstractmethod
    async def get_robot_status(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def get_geo_pose_history(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def get_current_pose(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def validate_goal(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def navigate_to_pose(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def cancel_navigation(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def get_navigation_status(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def compute_path(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def clear_local_costmap(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def clear_global_costmap(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def execute_navigation_skill(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def cancel_mission(self) -> dict[str, Any]:
        raise NotImplementedError
