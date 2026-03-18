from __future__ import annotations

from typing import Any


async def resolve(uri: str, nav_adapter: Any) -> dict[str, Any]:
    if uri == "nav://robot/status":
        return await nav_adapter.get_robot_status()
    if uri == "nav://robot/geo_history":
        return await nav_adapter.get_geo_pose_history()
    if uri == "nav://robot/pose":
        return await nav_adapter.get_current_pose()
    if uri == "nav://navigation/status":
        return await nav_adapter.get_navigation_status()
    raise KeyError(uri)
