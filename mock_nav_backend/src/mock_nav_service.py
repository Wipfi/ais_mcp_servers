from __future__ import annotations

import math
import random
import threading
import time
from dataclasses import dataclass
from os import getenv
from typing import Any

from fastapi import FastAPI

from mcp_bridge.src.semantic_scenario import default_robot_geo_history
from mcp_bridge.src.safety import validate_pose_args
from .mock_mission_executor import MockMissionConfig, MockMissionExecutor


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(slots=True)
class MockNavConfig:
    step_time_sec: float
    fail_prob: float
    enable_failure_zones: bool
    default_pose: tuple[float, float, float, str]
    mission_root: str

    @classmethod
    def from_env(cls) -> "MockNavConfig":
        raw_pose = getenv("MOCK_NAV_DEFAULT_POSE", "0.0,0.0,0.0,map").split(",")
        x, y, yaw = (float(raw_pose[0]), float(raw_pose[1]), float(raw_pose[2]))
        frame_id = raw_pose[3] if len(raw_pose) > 3 else "map"
        return cls(
            step_time_sec=float(getenv("MOCK_NAV_STEP_TIME_SEC", "0.5")),
            fail_prob=float(getenv("MOCK_NAV_FAIL_PROB", "0.0")),
            enable_failure_zones=_as_bool(getenv("MOCK_NAV_ENABLE_FAILURE_ZONES"), default=False),
            default_pose=(x, y, yaw, frame_id),
            mission_root=getenv("MISSION_ROOT", "/workspace/missions"),
        )


class MockNavState:
    def __init__(self, config: MockNavConfig) -> None:
        self.config = config
        x, y, yaw, frame_id = config.default_pose
        self.pose = {"x": x, "y": y, "yaw": yaw, "frame_id": frame_id}
        self.nav_state = "IDLE"
        self.active_goal: dict[str, Any] | None = None
        self.goal_id: str | None = None
        self.progress = 0.0
        self.last_error: str | None = None
        self.localization_ok = True
        self.battery_percent = 87.0
        self.geo_history = default_robot_geo_history()
        self.skill_execution_log: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="mock-nav-state")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def _run_loop(self) -> None:
        while not self._stop.is_set():
            with self._lock:
                if self.active_goal is not None and self.nav_state == "RUNNING":
                    self._advance_goal()
            time.sleep(self.config.step_time_sec)

    def _advance_goal(self) -> None:
        assert self.active_goal is not None
        if random.random() < self.config.fail_prob or self._in_failure_zone(self.active_goal):
            self.nav_state = "FAILED"
            self.last_error = "simulated navigation failure"
            self.active_goal = None
            self.progress = 0.0
            return
        dx = float(self.active_goal["x"]) - float(self.pose["x"])
        dy = float(self.active_goal["y"]) - float(self.pose["y"])
        dist = math.hypot(dx, dy)
        if dist < 0.1:
            self.pose["x"] = float(self.active_goal["x"])
            self.pose["y"] = float(self.active_goal["y"])
            self.pose["yaw"] = float(self.active_goal.get("yaw", 0.0))
            self.nav_state = "SUCCEEDED"
            self.active_goal = None
            self.progress = 1.0
            return
        step = min(0.5, dist)
        self.pose["x"] += (dx / dist) * step
        self.pose["y"] += (dy / dist) * step
        self.progress = min(0.99, self.progress + 0.2)

    def _in_failure_zone(self, goal: dict[str, Any]) -> bool:
        if not self.config.enable_failure_zones:
            return False
        return float(goal["x"]) > 5.0 and float(goal["y"]) > 5.0

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "pose": dict(self.pose),
                "nav_active": self.nav_state == "RUNNING",
                "active_goal": self.active_goal,
                "localization_ok": self.localization_ok,
                "battery_percent": self.battery_percent,
                "backend_mode": "mock",
                "geo_pose": dict(self.geo_history[-1]),
                "executed_skills": [dict(skill) for skill in self.skill_execution_log],
                "timestamp": time.time(),
            }

    def navigation_status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "state": self.nav_state,
                "goal_id": self.goal_id,
                "progress": round(self.progress, 3),
                "message": "mock navigation status",
                "last_error": self.last_error,
            }

    def validate_goal(self, payload: dict[str, Any]) -> dict[str, Any]:
        return validate_pose_args(
            float(payload["x"]),
            float(payload["y"]),
            float(payload.get("yaw", 0.0)),
            str(payload.get("frame_id", "map")),
        )

    def navigate(self, payload: dict[str, Any]) -> dict[str, Any]:
        precheck = payload.get("precheck") or self.validate_goal(payload)
        if not precheck["valid"]:
            return {
                "accepted": False,
                "goal_id": None,
                "precheck": precheck,
                "estimated_path_length_m": None,
                "message": precheck.get("reason", "goal validation failed"),
            }
        with self._lock:
            self.goal_id = f"goal-{int(time.time() * 1000)}"
            self.active_goal = dict(precheck["normalized_goal"])
            self.nav_state = "RUNNING"
            self.progress = 0.0
            self.last_error = None
            path = self.compute_path({"goal": self.active_goal, "frame_id": self.active_goal["frame_id"]})
            return {
                "accepted": True,
                "goal_id": self.goal_id,
                "precheck": precheck,
                "estimated_path_length_m": path["path_length_m"],
                "message": "goal accepted by mock backend",
            }

    def cancel(self) -> dict[str, Any]:
        with self._lock:
            previous_goal = self.goal_id
            self.active_goal = None
            self.goal_id = None
            self.nav_state = "CANCELLED"
            self.progress = 0.0
            return {"cancelled": previous_goal is not None, "previous_goal_id": previous_goal}

    def geo_pose_history(self) -> dict[str, Any]:
        with self._lock:
            return {
                "trace_points": [dict(point) for point in self.geo_history],
                "sample_count": len(self.geo_history),
                "frame": "wgs84",
                "height_reference": "meters_above_sea_level",
            }

    def execute_navigation_skill(self, payload: dict[str, Any]) -> dict[str, Any]:
        skill = dict(payload.get("skill") or payload)
        goal_pose = dict(skill.get("goal_pose") or {})
        nav_result = self.navigate(goal_pose)
        if not nav_result.get("accepted"):
            return {
                "accepted": False,
                "skill_id": skill.get("skill_id"),
                "skill_type": skill.get("skill_type"),
                "semantic_label": skill.get("semantic_label"),
                "navigation": nav_result,
            }

        deadline = time.time() + max(2.0, self.config.step_time_sec * 500.0)
        last_status = self.navigation_status()
        while time.time() < deadline:
            time.sleep(self.config.step_time_sec)
            last_status = self.navigation_status()
            if last_status["state"] != "RUNNING":
                break

        log_entry = {
            "skill_id": skill.get("skill_id"),
            "skill_type": skill.get("skill_type"),
            "semantic_label": skill.get("semantic_label"),
            "instruction": skill.get("instruction"),
            "goal_pose": dict(goal_pose),
            "state": last_status["state"],
        }
        with self._lock:
            self.skill_execution_log.append(log_entry)
        return {
            "accepted": True,
            "skill_id": skill.get("skill_id"),
            "skill_type": skill.get("skill_type"),
            "semantic_label": skill.get("semantic_label"),
            "goal_pose": dict(goal_pose),
            "navigation": last_status,
            "current_pose": dict(self.snapshot()["pose"]),
        }

    def compute_path(self, payload: dict[str, Any]) -> dict[str, Any]:
        start = payload.get("start") or self.pose
        goal = payload.get("goal") or payload
        dx = float(goal["x"]) - float(start["x"])
        dy = float(goal["y"]) - float(start["y"])
        path_length = round(math.hypot(dx, dy), 3)
        duration = round(path_length / 0.5, 1)
        return {
            "path_found": True,
            "path_length_m": path_length,
            "estimated_duration_s": duration,
            "geometry": [
                {"x": float(start["x"]), "y": float(start["y"])},
                {"x": float(goal["x"]), "y": float(goal["y"])},
            ],
        }


def create_app() -> FastAPI:
    config = MockNavConfig.from_env()
    nav_state = MockNavState(config)
    mission_executor = MockMissionExecutor(MockMissionConfig.from_env())
    app = FastAPI(title="mock_nav_backend", version="0.1.0")

    @app.on_event("startup")
    async def startup() -> None:
        nav_state.start()
        mission_executor.start()

    @app.on_event("shutdown")
    async def shutdown() -> None:
        mission_executor.stop()
        nav_state.stop()

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "backend_mode": "mock",
            "mission_root": config.mission_root,
            "active_mission_id": mission_executor.active_mission_id,
        }

    @app.get("/status")
    async def status() -> dict[str, Any]:
        data = nav_state.snapshot()
        data["mission"] = mission_executor.snapshot()
        return data

    @app.get("/pose")
    async def pose() -> dict[str, Any]:
        return nav_state.snapshot()["pose"]

    @app.get("/geo/history")
    async def geo_history() -> dict[str, Any]:
        return nav_state.geo_pose_history()

    @app.post("/validate_goal")
    async def validate_goal(payload: dict[str, Any]) -> dict[str, Any]:
        return nav_state.validate_goal(payload)

    @app.post("/navigate")
    async def navigate(payload: dict[str, Any]) -> dict[str, Any]:
        return nav_state.navigate(payload)

    @app.post("/cancel")
    async def cancel() -> dict[str, Any]:
        return nav_state.cancel()

    @app.get("/navigation/status")
    async def navigation_status() -> dict[str, Any]:
        return nav_state.navigation_status()

    @app.post("/compute_path")
    async def compute_path(payload: dict[str, Any]) -> dict[str, Any]:
        return nav_state.compute_path(payload)

    @app.post("/costmap/clear/local")
    async def clear_local_costmap() -> dict[str, Any]:
        return {"cleared": True, "scope": "local", "backend_mode": "mock"}

    @app.post("/costmap/clear/global")
    async def clear_global_costmap() -> dict[str, Any]:
        return {"cleared": True, "scope": "global", "backend_mode": "mock"}

    @app.post("/skills/execute")
    async def execute_navigation_skill(payload: dict[str, Any]) -> dict[str, Any]:
        return nav_state.execute_navigation_skill(payload)

    @app.post("/mission/cancel")
    async def cancel_mission() -> dict[str, Any]:
        nav_result = nav_state.cancel()
        mission_result = mission_executor.request_cancel()
        return {"navigation": nav_result, "mission": mission_result}

    return app


app = create_app()
