from __future__ import annotations

import json
import random
import threading
import time
from dataclasses import dataclass
from os import getenv
from pathlib import Path
from typing import Any

from mcp_bridge.src.mission_root import (
    MissionPaths,
    archive_mission,
    parse_gpx_file,
    update_diff,
    write_status,
)


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(slots=True)
class MockMissionConfig:
    mission_root: str
    step_time_sec: float
    loop_sleep_sec: float
    fail_prob: float
    allow_cancelled_state: bool

    @classmethod
    def from_env(cls) -> "MockMissionConfig":
        return cls(
            mission_root=getenv("MISSION_ROOT", "/workspace/missions"),
            step_time_sec=float(getenv("MOCK_MISSION_STEP_TIME_SEC", "1.0")),
            loop_sleep_sec=float(getenv("MOCK_LOOP_SLEEP_SEC", "0.5")),
            fail_prob=float(getenv("MOCK_MISSION_FAIL_PROB", "0.0")),
            allow_cancelled_state=_as_bool(getenv("MOCK_ALLOW_CANCELLED_STATE"), default=True),
        )


class MockMissionExecutor:
    def __init__(self, config: MockMissionConfig) -> None:
        self.config = config
        self.paths = MissionPaths(Path(config.mission_root))
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._cancel_requested = False
        self._cancel_reason: str | None = None
        self._active: dict[str, Any] | None = None

    @property
    def active_mission_id(self) -> str | None:
        with self._lock:
            return None if self._active is None else str(self._active["mission_id"])

    def request_cancel(self, reason: str = "cancel requested by bridge") -> dict[str, Any]:
        with self._lock:
            if self._active is None:
                return {"cancelled": False, "message": "no active mission"}
            self._cancel_requested = True
            self._cancel_reason = reason
            return {"cancelled": True, "mission_id": self._active["mission_id"], "message": reason}

    def start(self) -> None:
        if self._thread is not None:
            return
        self.paths.ensure()
        update_diff(self.config.mission_root, processed_cells=0, blocked_cells=0)
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="mock-mission-executor")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def _run_loop(self) -> None:
        while not self._stop.is_set():
            try:
                self._tick()
            except Exception as exc:  # pragma: no cover - defensive background logging
                print(f"[mock_mission_executor] loop error: {exc}", flush=True)
            time.sleep(self.config.loop_sleep_sec)

    def _tick(self) -> None:
        with self._lock:
            if self._active is None:
                self._maybe_accept_new_mission()
            else:
                self._advance_active_mission()

    def _maybe_accept_new_mission(self) -> None:
        inbox_files = sorted(self.paths.inbox.glob("*.gpx"))
        if not inbox_files:
            return
        source = inbox_files[0]
        parsed = parse_gpx_file(source)
        mission_id = parsed["mission_id"]
        archived = archive_mission(self.paths, mission_id, source)
        now = time.time()
        self._active = {
            "mission_id": mission_id,
            "waypoints": parsed["waypoints"],
            "current_index": 0,
            "state": "RUNNING",
            "start_time": now,
            "last_update_time": now,
            "goal_count_total": len(parsed["waypoints"]),
            "goal_count_completed": 0,
            "archive_path": str(archived),
        }
        self._cancel_requested = False
        self._cancel_reason = None
        self._write_active_status()

    def _advance_active_mission(self) -> None:
        assert self._active is not None
        mission_id = self._active["mission_id"]
        if self._cancel_requested:
            state = "CANCELLED" if self.config.allow_cancelled_state else "FAILED"
            self._write_terminal_status(
                state=state,
                error_code="MISSION_CANCELLED",
                error_msg=self._cancel_reason or "cancel requested",
            )
            self._active = None
            self._cancel_requested = False
            self._cancel_reason = None
            return

        current_index = int(self._active["current_index"])
        waypoints = list(self._active["waypoints"])
        if current_index >= len(waypoints):
            self._write_terminal_status(state="COMPLETED", error_code=None, error_msg=None)
            self._active = None
            update_diff(self.config.mission_root, processed_cells=max(1, len(waypoints)), blocked_cells=0)
            return

        if random.random() < self.config.fail_prob:
            self._write_terminal_status(
                state="FAILED",
                error_code="MOCK_FAILURE",
                error_msg="simulated mission executor failure",
            )
            self._active = None
            update_diff(self.config.mission_root, processed_cells=current_index, blocked_cells=1)
            return

        time.sleep(self.config.step_time_sec)
        self._active["current_index"] = current_index + 1
        self._active["goal_count_completed"] = current_index + 1
        self._active["last_update_time"] = time.time()
        update_diff(self.config.mission_root, processed_cells=current_index + 1, blocked_cells=0)
        if current_index + 1 >= len(waypoints):
            self._write_terminal_status(state="COMPLETED", error_code=None, error_msg=None)
            self._active = None
            return
        self._write_active_status()

    def _write_active_status(self) -> None:
        assert self._active is not None
        idx = int(self._active["current_index"])
        waypoints = list(self._active["waypoints"])
        current_waypoint = waypoints[min(idx, len(waypoints) - 1)]
        status = {
            "mission_id": self._active["mission_id"],
            "state": "RUNNING",
            "current_task": current_waypoint["name"],
            "current_task_type": "waypoint",
            "current_task_class": current_waypoint["class"],
            "error_code": None,
            "error_msg": None,
            "progress": round(idx / max(len(waypoints), 1), 3),
            "start_time": self._active["start_time"],
            "last_update_time": self._active["last_update_time"],
            "goal_count_total": self._active["goal_count_total"],
            "goal_count_completed": self._active["goal_count_completed"],
            "cancel_requested": self._cancel_requested,
            "cancel_reason": self._cancel_reason,
            "nav_goal_id": f"mock-mission-{self._active['mission_id']}",
        }
        write_status(self.config.mission_root, self._active["mission_id"], status)

    def _write_terminal_status(self, *, state: str, error_code: str | None, error_msg: str | None) -> None:
        assert self._active is not None
        total = int(self._active["goal_count_total"])
        completed = int(self._active["goal_count_completed"])
        status = {
            "mission_id": self._active["mission_id"],
            "state": state,
            "current_task": None,
            "current_task_type": None,
            "current_task_class": None,
            "error_code": error_code,
            "error_msg": error_msg,
            "progress": round(completed / max(total, 1), 3),
            "start_time": self._active["start_time"],
            "last_update_time": time.time(),
            "goal_count_total": total,
            "goal_count_completed": completed if state != "COMPLETED" else total,
            "cancel_requested": self._cancel_requested,
            "cancel_reason": self._cancel_reason,
            "nav_goal_id": f"mock-mission-{self._active['mission_id']}",
        }
        write_status(self.config.mission_root, self._active["mission_id"], status)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            if self._active is None:
                return {"active_mission_id": None, "state": "IDLE"}
            status_path = self.paths.mission_status_path(self._active["mission_id"])
            if not status_path.exists():
                return {"active_mission_id": self._active["mission_id"], "state": "RUNNING"}
            return json.loads(status_path.read_text(encoding="utf-8"))
