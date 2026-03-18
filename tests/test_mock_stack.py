from __future__ import annotations

import time

from mock_nav_backend.src.mock_nav_service import MockNavConfig, MockNavState


def test_mock_nav_state_accepts_and_completes_goal():
    state = MockNavState(
        MockNavConfig(
            step_time_sec=0.01,
            fail_prob=0.0,
            enable_failure_zones=False,
            default_pose=(0.0, 0.0, 0.0, "map"),
            mission_root="/tmp/unused",
        )
    )
    state.start()
    try:
        result = state.navigate({"x": 1.0, "y": 1.0, "yaw": 0.0, "frame_id": "map"})
        assert result["accepted"] is True
        deadline = time.time() + 1.0
        while time.time() < deadline:
            status = state.navigation_status()
            if status["state"] == "SUCCEEDED":
                break
            time.sleep(0.02)
        else:
            raise AssertionError("navigation did not succeed in time")
        pose = state.snapshot()["pose"]
        assert round(pose["x"], 1) == 1.0
        assert round(pose["y"], 1) == 1.0
    finally:
        state.stop()


def test_mock_nav_state_executes_semantic_skill():
    state = MockNavState(
        MockNavConfig(
            step_time_sec=0.01,
            fail_prob=0.0,
            enable_failure_zones=False,
            default_pose=(0.0, 0.0, 0.0, "map"),
            mission_root="/tmp/unused",
        )
    )
    state.start()
    try:
        history = state.geo_pose_history()
        assert history["sample_count"] >= 1
        result = state.execute_navigation_skill(
            {
                "skill": {
                    "skill_id": "leave_hauptplatz",
                    "skill_type": "leave_plaza",
                    "semantic_label": "Leave Grazer Hauptplatz",
                    "instruction": "Leave the square.",
                    "goal_pose": {"x": 1.5, "y": 0.0, "yaw": 0.0, "frame_id": "map"},
                }
            }
        )
        assert result["accepted"] is True
        assert result["navigation"]["state"] == "SUCCEEDED"
        assert state.skill_execution_log[0]["skill_id"] == "leave_hauptplatz"
    finally:
        state.stop()
