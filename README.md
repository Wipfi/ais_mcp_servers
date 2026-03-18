# ais_mcp_servers

Containerized mock prototype for an agent + MCP-style bridge + mock nav backend + mock Valhalla backend.

The first version prioritizes a runnable mocked stack while preserving the existing navstack external mission planner contract:

- GPX missions in `missions/inbox`
- archived GPX in `missions/archive`
- status JSON in `missions/status`
- diff TIFF files in `missions/diff`

## Repository layout

- `agent/`: terminal chat agent and scripted demos
- `mcp_bridge/`: tool/resource bridge with mission/file-contract support
- `mock_nav_backend/`: mock navigation state plus mock mission executor
- `mock_valhalla/`: synthetic Valhalla-like HTTP service
- `tests/`: focused automated tests
- `docs/`: architecture, demo scenarios, and real-navstack gaps
- `examples/`: example mission and transcript material
- `missions/`: shared runtime mission directories

## Supported modes

### Fully mocked demo

This is the main supported mode today.

- `agent`
- `mcp_bridge`
- `mock_nav_backend`
- `mock_valhalla`

### LLM provider modes

- `LLM_PROVIDER=scripted`: offline deterministic mode for demos/tests
- `LLM_PROVIDER=ollama`: containerized local model via the `ollama` service in `docker-compose.yml`
- `LLM_PROVIDER=openai`: external OpenAI-compatible model endpoint

## Quick start

1. Copy the example environment:

```bash
cp .env.example .env
```

2. Start the fully mocked stack:

```bash
docker compose --profile mock up --build
```

This starts all services and runs the scripted demo in the `agent` container by default.

## Docker with containerized Ollama

To run the stack with an Ollama container instead of the scripted provider:

1. Copy the example environment:

```bash
cp .env.example .env
```

2. Set:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://ollama:11434/v1
OLLAMA_MODEL=llama3.1:8b
```

3. Start the local-LLM profile:

```bash
docker compose --profile local-llm up --build
```

What happens:

- `ollama` starts as its own container
- `ollama_pull` pulls `${OLLAMA_MODEL}` into the shared Ollama volume
- the `agent` container waits for both the bridge and the requested Ollama model before starting

The first run can take a while because the model has to be downloaded into the Ollama volume.

## Interactive chat

If you want an interactive terminal session instead of the scripted demo:

```bash
docker compose run --rm agent python -m agent.src.main chat
```

Useful example prompts:

- `where are you?`
- `navigate to x 3.0 y 4.0 yaw 0.0`
- `compute a route from depot to field a`
- `submit a demo mission`
- `mission status for demo_mission`
- `cancel the current mission`
- `what is the current diff summary?`
- `please replan from the current diff`

## Running without Docker

Install the dev dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Then start the services in separate terminals:

```bash
uvicorn mock_nav_backend.src.mock_nav_service:app --host 0.0.0.0 --port 8010
uvicorn mock_valhalla.src.mock_valhalla_service:app --host 0.0.0.0 --port 8020
uvicorn mcp_bridge.src.server:app --host 0.0.0.0 --port 8000
python -m agent.src.main chat
```

## Demo runner

Run all scripted scenarios:

```bash
python -m agent.src.main demo --scenario all
```

Run a single scenario:

```bash
python -m agent.src.main demo --scenario demo3
```

Scenarios are documented in [docs/demo_scenarios.md](docs/demo_scenarios.md).

## Tests

Run the focused automated tests with:

```bash
pytest
```

The test suite covers:

- file-contract-compatible archive/status/diff behavior
- mock navigation goal execution
- bridge tool logic
- scripted agent tool usage

## Live Ollama smoke test

There is also an optional live smoke test that uses a real local Ollama model through the OpenAI-compatible endpoint.

This is intentionally not part of the default `pytest` run.

Requirements:

- reachable Ollama endpoint
- at least one pulled local model

Run it with:

```bash
bash scripts/run_live_ollama_smoke.sh
```

Useful overrides:

```bash
OLLAMA_BASE_URL=http://127.0.0.1:11434/v1
OLLAMA_MODEL=llama3.1:8b
bash scripts/run_live_ollama_smoke.sh
```

If `OLLAMA_MODEL` is unset, the test tries to use the first locally available Ollama model.

When you are using the Compose-based Ollama service from the host, the default host-side smoke-test URL remains:

```bash
OLLAMA_BASE_URL=http://127.0.0.1:11434/v1
```

## Mission file contract preserved in mock mode

The mock mission executor preserves the required file-based behavior:

- `submit_gpx_mission` writes to `missions/inbox/<mission_id>.gpx`
- accepted missions are moved to `missions/archive/<mission_id>.gpx`
- normalized status is written to `missions/status/<mission_id>.json`
- diff updates are written to `missions/diff/mission_diff.tif`

Minimal GPX format expected:

- `metadata/name` as `mission_id`
- waypoint `name`
- waypoint `lat` / `lon`
- waypoint `extensions/class`

Class mapping preserved:

- `0` = follow waypoints standard
- `1` = box treatment
- `2` = follow waypoints precise

## Bridge API

The bridge exposes a lightweight MCP-style HTTP surface:

- `GET /tools`
- `POST /tools/{tool_name}`
- `GET /resources?uri=...`

Suggested resource URIs:

- `nav://robot/status`
- `nav://robot/pose`
- `nav://navigation/status`
- `mission://active`
- `mission://status/<mission_id>`
- `mission://diff/summary`
- `valhalla://last/route`

## Notes

- `RosNavAdapter` is scaffolded but intentionally partial in this first prototype.
- Real cancellation semantics for navstack are documented in [docs/navstack_gaps.md](docs/navstack_gaps.md).
- Architecture notes live in [docs/architecture.md](docs/architecture.md).
