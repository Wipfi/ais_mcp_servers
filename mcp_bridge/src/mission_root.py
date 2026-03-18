from __future__ import annotations

import json
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import tifffile

from .safety import validate_lat_lon, validate_mission_id


GPX_NS = "http://www.topografix.com/GPX/1/1"
NSMAP = {"gpx": GPX_NS}
ET.register_namespace("", GPX_NS)


@dataclass(slots=True)
class MissionPaths:
    root: Path

    @property
    def inbox(self) -> Path:
        return self.root / "inbox"

    @property
    def archive(self) -> Path:
        return self.root / "archive"

    @property
    def status(self) -> Path:
        return self.root / "status"

    @property
    def diff(self) -> Path:
        return self.root / "diff"

    def ensure(self) -> None:
        for path in (self.inbox, self.archive, self.status, self.diff):
            path.mkdir(parents=True, exist_ok=True)

    def mission_status_path(self, mission_id: str) -> Path:
        return self.status / f"{mission_id}.json"

    def mission_inbox_path(self, mission_id: str) -> Path:
        return self.inbox / f"{mission_id}.gpx"

    def mission_archive_path(self, mission_id: str) -> Path:
        return self.archive / f"{mission_id}.gpx"

    def diff_path(self) -> Path:
        return self.diff / "mission_diff.tif"

    def diff_timestamp_path(self) -> Path:
        return self.diff / "mission_diff_timestamp.tif"


def mission_paths(mission_root: str | Path) -> MissionPaths:
    paths = MissionPaths(Path(mission_root))
    paths.ensure()
    return paths


def _gpx_tag(tag: str) -> str:
    return f"{{{GPX_NS}}}{tag}"


def parse_gpx_content(gpx_content: str, fallback_mission_id: str | None = None) -> dict[str, Any]:
    root = ET.fromstring(gpx_content)
    metadata = root.find("gpx:metadata", NSMAP)
    mission_name = metadata.findtext("gpx:name", default="", namespaces=NSMAP) if metadata is not None else ""
    mission_id = mission_name.strip() or (fallback_mission_id or "mission")
    ok, reason = validate_mission_id(mission_id)
    if not ok:
        raise ValueError(reason)

    waypoints: list[dict[str, Any]] = []
    for index, wpt in enumerate(root.findall("gpx:wpt", NSMAP)):
        lat = float(wpt.attrib["lat"])
        lon = float(wpt.attrib["lon"])
        valid, reason = validate_lat_lon(lat, lon)
        if not valid:
            raise ValueError(reason)
        name = wpt.findtext("gpx:name", default=f"wp{index}", namespaces=NSMAP).strip() or f"wp{index}"
        extensions = wpt.find("gpx:extensions", NSMAP)
        waypoint_class = 0
        if extensions is not None:
            class_elem = extensions.find("class")
            if class_elem is not None and class_elem.text is not None:
                waypoint_class = int(class_elem.text.strip())
        waypoints.append(
            {
                "name": name,
                "lat": lat,
                "lon": lon,
                "class": waypoint_class,
            }
        )
    if not waypoints:
        raise ValueError("GPX mission must contain at least one waypoint")
    return {"mission_id": mission_id, "waypoints": waypoints}


def parse_gpx_file(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    return parse_gpx_content(path.read_text(encoding="utf-8"), fallback_mission_id=path.stem)


def build_gpx(mission_id: str, waypoints: list[dict[str, Any]]) -> str:
    ok, reason = validate_mission_id(mission_id)
    if not ok:
        raise ValueError(reason)
    root = ET.Element(_gpx_tag("gpx"), attrib={"version": "1.1", "creator": "ais_mcp_servers"})
    metadata = ET.SubElement(root, _gpx_tag("metadata"))
    ET.SubElement(metadata, _gpx_tag("name")).text = mission_id
    for waypoint in waypoints:
        lat = float(waypoint["lat"])
        lon = float(waypoint["lon"])
        valid, reason = validate_lat_lon(lat, lon)
        if not valid:
            raise ValueError(reason)
        wpt = ET.SubElement(root, _gpx_tag("wpt"), attrib={"lat": str(lat), "lon": str(lon)})
        ET.SubElement(wpt, _gpx_tag("name")).text = str(waypoint.get("name", "wp"))
        extensions = ET.SubElement(wpt, _gpx_tag("extensions"))
        ET.SubElement(extensions, "class").text = str(int(waypoint.get("class", 0)))
    return ET.tostring(root, encoding="unicode")


def write_gpx_file(mission_root_path: str | Path, mission_id: str, gpx_content: str) -> Path:
    paths = mission_paths(mission_root_path)
    parsed = parse_gpx_content(gpx_content, fallback_mission_id=mission_id)
    target = paths.mission_inbox_path(parsed["mission_id"])
    target.write_text(gpx_content, encoding="utf-8")
    return target


def write_waypoints_as_gpx(mission_root_path: str | Path, mission_id: str, waypoints: list[dict[str, Any]]) -> Path:
    gpx_content = build_gpx(mission_id, waypoints)
    return write_gpx_file(mission_root_path, mission_id, gpx_content)


def list_missions(mission_root_path: str | Path) -> dict[str, list[str]]:
    paths = mission_paths(mission_root_path)
    return {
        "inbox": sorted(path.stem for path in paths.inbox.glob("*.gpx")),
        "archive": sorted(path.stem for path in paths.archive.glob("*.gpx")),
        "status": sorted(path.stem for path in paths.status.glob("*.json")),
    }


def read_status(mission_root_path: str | Path, mission_id: str) -> dict[str, Any]:
    status_path = mission_paths(mission_root_path).mission_status_path(mission_id)
    if not status_path.exists():
        return {
            "mission_id": mission_id,
            "state": "UNKNOWN",
            "current_task": None,
            "current_task_type": None,
            "current_task_class": None,
            "error_code": None,
            "error_msg": None,
        }
    data = json.loads(status_path.read_text(encoding="utf-8"))
    return {
        "mission_id": data.get("mission_id", mission_id),
        "state": data.get("state", "UNKNOWN"),
        "current_task": data.get("current_task"),
        "current_task_type": data.get("current_task_type"),
        "current_task_class": data.get("current_task_class"),
        "error_code": data.get("error_code"),
        "error_msg": data.get("error_msg"),
        "progress": data.get("progress"),
        "start_time": data.get("start_time"),
        "last_update_time": data.get("last_update_time"),
        "goal_count_total": data.get("goal_count_total"),
        "goal_count_completed": data.get("goal_count_completed"),
        "cancel_requested": data.get("cancel_requested", False),
        "cancel_reason": data.get("cancel_reason"),
        "nav_goal_id": data.get("nav_goal_id"),
    }


def write_status(mission_root_path: str | Path, mission_id: str, status: dict[str, Any]) -> Path:
    path = mission_paths(mission_root_path).mission_status_path(mission_id)
    path.write_text(json.dumps(status, indent=2, sort_keys=True), encoding="utf-8")
    return path


def active_mission_id(mission_root_path: str | Path) -> str | None:
    for status_file in mission_paths(mission_root_path).status.glob("*.json"):
        status = json.loads(status_file.read_text(encoding="utf-8"))
        if status.get("state") == "RUNNING":
            return str(status.get("mission_id", status_file.stem))
    return None


def ensure_diff_files(mission_root_path: str | Path, shape: tuple[int, int] = (32, 32)) -> None:
    paths = mission_paths(mission_root_path)
    if not paths.diff_path().exists():
        tifffile.imwrite(paths.diff_path(), np.zeros(shape, dtype=np.uint8))
    if not paths.diff_timestamp_path().exists():
        tifffile.imwrite(paths.diff_timestamp_path(), np.zeros(shape, dtype=np.uint32))


def update_diff(
    mission_root_path: str | Path,
    *,
    processed_cells: int = 0,
    blocked_cells: int = 0,
    shape: tuple[int, int] = (32, 32),
) -> None:
    ensure_diff_files(mission_root_path, shape=shape)
    diff = np.zeros(shape, dtype=np.uint8)
    if processed_cells:
        diff.flat[:processed_cells] = 2
    if blocked_cells:
        diff.flat[processed_cells : processed_cells + blocked_cells] = 3
    tifffile.imwrite(mission_paths(mission_root_path).diff_path(), diff)
    timestamp = np.full(shape, int(time.time()), dtype=np.uint32)
    tifffile.imwrite(mission_paths(mission_root_path).diff_timestamp_path(), timestamp)


def diff_summary(mission_root_path: str | Path) -> dict[str, Any]:
    ensure_diff_files(mission_root_path)
    diff = tifffile.imread(mission_paths(mission_root_path).diff_path())
    timestamp = tifffile.imread(mission_paths(mission_root_path).diff_timestamp_path())
    latest = int(timestamp.max()) if getattr(timestamp, "size", 0) else None
    return {
        "processed_cells": int(np.count_nonzero(diff == 2)),
        "blocked_cells": int(np.count_nonzero(diff == 3)),
        "latest_timestamp": latest,
    }


def archive_mission(paths: MissionPaths, mission_id: str, source_path: Path) -> Path:
    target = paths.mission_archive_path(mission_id)
    source_path.replace(target)
    return target


def latest_archived_mission(mission_root_path: str | Path) -> Path | None:
    archive_dir = mission_paths(mission_root_path).archive
    candidates = list(archive_dir.glob("*.gpx"))
    if not candidates:
        return None
    return max(candidates, key=lambda path: path.stat().st_mtime)


def replan_mission(
    mission_root_path: str | Path,
    source_mission_id: str | None = None,
    *,
    suffix: str | None = None,
) -> dict[str, Any]:
    paths = mission_paths(mission_root_path)
    if source_mission_id is not None:
        source = paths.mission_archive_path(source_mission_id)
    else:
        source = latest_archived_mission(mission_root_path)
    if source is None or not source.exists():
        raise FileNotFoundError("no archived mission available for replanning")
    parsed = parse_gpx_file(source)
    mission_id = f"{parsed['mission_id']}_{suffix or f'replan_{int(time.time())}'}"
    target = write_waypoints_as_gpx(mission_root_path, mission_id, parsed["waypoints"])
    return {
        "source_mission_id": parsed["mission_id"],
        "new_mission_id": mission_id,
        "path": str(target),
        "waypoint_count": len(parsed["waypoints"]),
    }
