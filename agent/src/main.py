from __future__ import annotations

import argparse
import asyncio

from .cli import AgentRunner, chat_loop
from .config import AgentConfig
from .demo_runner import list_scenarios, run_demo_scenarios
from .llm_client import OllamaLLMClient, OpenAILLMClient, ScriptedLLMClient


def build_client(config: AgentConfig):
    if config.llm_provider == "openai":
        return OpenAILLMClient(
            base_url=config.openai_base_url,
            model=config.openai_model,
            api_key=config.openai_api_key,
        )
    if config.llm_provider == "ollama":
        return OllamaLLMClient(
            base_url=config.ollama_base_url,
            model=config.ollama_model,
        )
    return ScriptedLLMClient()


async def _run() -> None:
    parser = argparse.ArgumentParser(description="AIS MCP agent")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("chat", help="Run interactive chat")
    demo_parser = sub.add_parser("demo", help="Run scripted demo scenarios")
    demo_parser.add_argument("--scenario", default=AgentConfig.from_env().demo_scenario, choices=["all", *list(list_scenarios())])

    args = parser.parse_args()
    config = AgentConfig.from_env()
    runner = AgentRunner(bridge_url=config.bridge_url, llm_client=build_client(config), verbose=True)

    if args.command == "chat":
        await chat_loop(runner)
        return
    await run_demo_scenarios(runner, args.scenario)


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
