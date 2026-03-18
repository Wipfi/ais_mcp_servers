from __future__ import annotations

from typing import Any

from .nav_adapter_base import NavAdapterBase


class RosNavAdapter(NavAdapterBase):
    async def _not_implemented(self, capability: str) -> dict[str, Any]:
        return {
            "supported": False,
            "backend_mode": "real",
            "message": f"{capability} is not implemented yet in the ROS/Nav adapter scaffold",
        }

    async def get_robot_status(self) -> dict[str, Any]:
        return await self._not_implemented("get_robot_status")

    async def get_geo_pose_history(self) -> dict[str, Any]:
        return await self._not_implemented("get_geo_pose_history")

    async def get_current_pose(self) -> dict[str, Any]:
        return await self._not_implemented("get_current_pose")

    async def validate_goal(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._not_implemented("validate_goal")

    async def navigate_to_pose(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._not_implemented("navigate_to_pose")

    async def cancel_navigation(self) -> dict[str, Any]:
        return await self._not_implemented("cancel_navigation")

    async def get_navigation_status(self) -> dict[str, Any]:
        return await self._not_implemented("get_navigation_status")

    async def compute_path(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._not_implemented("compute_path")

    async def clear_local_costmap(self) -> dict[str, Any]:
        return await self._not_implemented("clear_local_costmap")

    async def clear_global_costmap(self) -> dict[str, Any]:
        return await self._not_implemented("clear_global_costmap")

    async def execute_navigation_skill(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._not_implemented("execute_navigation_skill")

    async def cancel_mission(self) -> dict[str, Any]:
        return await self._not_implemented("cancel_mission")
