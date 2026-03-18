from __future__ import annotations

import json
import time

from mcp_bridge.src.mission_root import diff_summary, mission_paths, write_waypoints_as_gpx
from mock_nav_backend.src.mock_mission_executor import MockMissionConfig, MockMissionExecutor


def test_mock_mission_executor_preserves_file_contract(tmp_path):
    mission_root = tmp_path / "missions"
    paths = mission_paths(mission_root)
    write_waypoints_as_gpx(
        mission_root,
        "demo_contract",
        [
            {"name": "wp0", "lat": 48.2082, "lon": 16.3738, "class": 0},
            {"name": "wp1", "lat": 48.2092, "lon": 16.3748, "class": 1},
        ],
    )

    executor = MockMissionExecutor(
        MockMissionConfig(
            mission_root=str(mission_root),
            step_time_sec=0.0,
            loop_sleep_sec=0.01,
            fail_prob=0.0,
            allow_cancelled_state=True,
        )
    )
    executor.start()
    try:
        deadline = time.time() + 2.0
        status_path = paths.mission_status_path("demo_contract")
        while time.time() < deadline:
            if status_path.exists():
                status = json.loads(status_path.read_text(encoding="utf-8"))
                if status["state"] == "COMPLETED":
                    break
            time.sleep(0.02)
        else:
            raise AssertionError("mission did not complete in time")
    finally:
        executor.stop()

    assert not paths.mission_inbox_path("demo_contract").exists()
    assert paths.mission_archive_path("demo_contract").exists()
    status = json.loads(paths.mission_status_path("demo_contract").read_text(encoding="utf-8"))
    assert status["state"] == "COMPLETED"
    assert status["goal_count_total"] == 2
    assert diff_summary(mission_root)["processed_cells"] >= 1
