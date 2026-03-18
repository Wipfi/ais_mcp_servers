# Demo Scenarios

## Demo 1: robot status + navigate

1. Ask where the robot is.
2. Agent calls `get_robot_status`.
3. Ask for navigation to `x/y`.
4. Agent calls `validate_goal`.
5. Agent calls `navigate_to_pose`.

## Demo 2: route through Valhalla

1. Ask for a route from `depot` to `field a`.
2. Agent calls `route_between_points`.
3. Distance and duration are summarized.

## Demo 3: mission submission + status polling

1. Ask to submit a demo mission.
2. Agent calls `submit_gpx_mission`.
3. Agent polls `get_mission_status`.
4. Mock mission executor archives the GPX and updates status.

## Demo 4: cancel current mission

1. Submit a mission.
2. Ask to cancel it.
3. Agent calls `cancel_mission`.
4. Mock backend returns cancellation state and explains the real-navstack gap.

## Demo 5: replan after failure

1. Ask for the current diff summary.
2. Agent calls `get_diff_summary`.
3. Ask to replan.
4. Agent calls `replan_from_diff`.

To make the failure path more visible, start the mock backend with a non-zero `MOCK_MISSION_FAIL_PROB`.
