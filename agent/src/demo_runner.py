from __future__ import annotations

import asyncio
from typing import Iterable

from .cli import AgentRunner


DEMO_SCENARIOS: dict[str, list[str]] = {
    "demo1": [
        "where are you?",
        "navigate to x 3.0 y 4.0 yaw 0.0",
    ],
    "demo2": [
        "compute a route from depot to field a",
    ],
    "demo3": [
        "submit a demo mission",
        "mission status for demo_mission",
    ],
    "demo4": [
        "submit a demo mission",
        "cancel the current mission",
    ],
    "demo5": [
        "what is the current diff summary?",
        "please replan from the current diff",
    ],
}


async def run_demo_scenarios(runner: AgentRunner, scenario: str) -> None:
    selected = DEMO_SCENARIOS.keys() if scenario == "all" else [scenario]
    for name in selected:
        print(f"\n=== {name} ===", flush=True)
        for prompt in DEMO_SCENARIOS[name]:
            print(f"[user] {prompt}", flush=True)
            response = await runner.run_turn(prompt)
            if response:
                print(f"[assistant] {response}", flush=True)
            await asyncio.sleep(0.1)


def list_scenarios() -> Iterable[str]:
    return DEMO_SCENARIOS.keys()
