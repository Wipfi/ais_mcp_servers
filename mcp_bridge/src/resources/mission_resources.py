from __future__ import annotations

from ..mission_root import active_mission_id, diff_summary, read_status


def resolve(uri: str, mission_root_path: str) -> dict:
    if uri == "mission://active":
        active = active_mission_id(mission_root_path)
        return {
            "active_mission_id": active,
            "status": read_status(mission_root_path, active) if active else None,
        }
    if uri.startswith("mission://status/"):
        mission_id = uri.removeprefix("mission://status/")
        return read_status(mission_root_path, mission_id)
    if uri == "mission://diff/summary":
        return diff_summary(mission_root_path)
    raise KeyError(uri)
