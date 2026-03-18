from __future__ import annotations

import re
from typing import Any


MISSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")


def validate_mission_id(mission_id: str) -> tuple[bool, str | None]:
    if not mission_id:
        return False, "mission_id must not be empty"
    if not MISSION_ID_RE.fullmatch(mission_id):
        return False, "mission_id may only contain letters, numbers, '_', '-', '.'"
    return True, None


def validate_lat_lon(lat: float, lon: float) -> tuple[bool, str | None]:
    if not -90.0 <= lat <= 90.0:
        return False, "latitude out of range"
    if not -180.0 <= lon <= 180.0:
        return False, "longitude out of range"
    return True, None


def validate_pose_args(x: float, y: float, yaw: float, frame_id: str) -> dict[str, Any]:
    warnings: list[str] = []
    if abs(x) > 1000 or abs(y) > 1000:
        warnings.append("goal is far from origin; verify frame and units")
    if frame_id.strip() == "":
        return {
            "valid": False,
            "warnings": warnings,
            "normalized_goal": None,
            "reason": "frame_id must not be empty",
        }
    normalized_yaw = float(yaw)
    while normalized_yaw > 3.141592653589793:
        normalized_yaw -= 2 * 3.141592653589793
    while normalized_yaw < -3.141592653589793:
        normalized_yaw += 2 * 3.141592653589793
    return {
        "valid": True,
        "warnings": warnings,
        "normalized_goal": {
            "x": float(x),
            "y": float(y),
            "yaw": normalized_yaw,
            "frame_id": frame_id,
        },
    }
