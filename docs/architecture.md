# Architecture

This repository is a mocked, containerized prototype for an agent-driven navigation orchestration stack.

## Services

- `agent`: terminal chat loop plus scripted demos
- `mcp_bridge`: tool/resource bridge with safety checks and file-contract awareness
- `mock_nav_backend`: mock navigation state machine plus mock mission executor
- `mock_valhalla`: synthetic Valhalla-like HTTP service

## Transport choices

The bridge exposes a minimal MCP-inspired HTTP API:

- `GET /tools`
- `POST /tools/{tool_name}`
- `GET /resources?uri=...`

This keeps the prototype lightweight while preserving the core tool/resource model expected by an MCP-style agent integration.

## Mock mission/file contract

The mock mission executor preserves the current external planner contract:

- GPX missions are written to `missions/inbox`
- accepted missions are archived to `missions/archive`
- execution status is written to `missions/status/<mission_id>.json`
- diff feedback is written to `missions/diff/mission_diff.tif`
- one active mission is processed at a time

## Backends

### Nav

- mock mode: HTTP calls to `mock_nav_backend`
- real mode: `RosNavAdapter` scaffold exists, but the real ROS/Nav2 integration is intentionally left partial in this prototype

### Valhalla

- mock mode: HTTP calls to `mock_valhalla`
- direct mock mode: in-process synthetic adapter for tests
- future real mode: configurable HTTP adapter against a real Valhalla deployment
