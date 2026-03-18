from __future__ import annotations

from dataclasses import dataclass
from os import getenv


@dataclass(slots=True)
class AgentConfig:
    bridge_url: str
    llm_provider: str
    ollama_base_url: str
    ollama_model: str
    openai_base_url: str
    openai_model: str
    openai_api_key: str | None
    demo_scenario: str

    @classmethod
    def from_env(cls) -> "AgentConfig":
        return cls(
            bridge_url=getenv("MCP_BRIDGE_URL", "http://mcp_bridge:8000"),
            llm_provider=getenv("LLM_PROVIDER", "scripted").strip().lower(),
            ollama_base_url=getenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434/v1"),
            ollama_model=getenv("OLLAMA_MODEL", "llama3.1:8b"),
            openai_base_url=getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            openai_model=getenv("OPENAI_MODEL", "gpt-5"),
            openai_api_key=getenv("OPENAI_API_KEY") or None,
            demo_scenario=getenv("DEMO_SCENARIO", "all"),
        )
