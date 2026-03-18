# Real Navstack Gaps

This prototype preserves the current file contract, but several MCP-facing capabilities still need explicit navstack-side support in the real system.

## Already assumed from the current contract

- GPX missions are written to `missions/inbox`
- accepted missions are archived to `missions/archive`
- status JSON is written to `missions/status`
- diff TIFF files are written under `missions/diff`
- one mission is active at a time

## Gaps for real integration

### Mission cancellation

Needed for `cancel_mission`.

Required backend behavior:

- stop the active mission cleanly
- cancel the active navigation goal
- define file/API semantics for cancelled missions

Current issue:

- the existing planner contract defines `IDLE`, `RUNNING`, `FAILED`, `COMPLETED`, but not `CANCELLED` or `ABORTED`

### Stable navigation cancellation

Needed for `cancel_navigation`.

Required backend behavior:

- expose a stable cancellation hook for the active Nav goal
- propagate that state back into mission execution

### Stable pose / navigation status query

Needed for:

- `get_robot_status`
- `get_current_pose`
- `get_navigation_status`

Required backend behavior:

- a clean adapter layer or service endpoint on top of ROS topics/actions

### Goal validation / path computation

Needed for:

- `validate_goal`
- `compute_path`

Required backend behavior:

- a stable pre-check / planner endpoint
- normalized planner/controller warnings

### Optional costmap clearing

Needed for:

- `clear_local_costmap`
- `clear_global_costmap`

### Richer mission status

Recommended additions:

- `progress`
- `start_time`
- `last_update_time`
- `goal_count_total`
- `goal_count_completed`
- `cancel_requested`
- `cancel_reason`
- `nav_goal_id`
