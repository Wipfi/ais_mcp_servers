# Mock Demo Transcript

```text
[user] where are you?
[tool] get_robot_status
[assistant] The robot is at x=0.0, y=0.0 in frame map.

[user] navigate to x 3.0 y 4.0 yaw 0.0
[tool] validate_goal
[tool] navigate_to_pose
[assistant] {
  "accepted": true,
  "goal_id": "goal-..."
}
```
