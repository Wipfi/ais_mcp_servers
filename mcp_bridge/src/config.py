from __future__ import annotations

from dataclasses import dataclass
from os import getenv


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(slots=True)
class BridgeConfig:
    mission_root: str
    nav_backend_mode: str
    valhalla_backend_mode: str
    nav_backend_url: str
    valhalla_base_url: str
    allow_mission_override: bool

    @classmethod
    def from_env(cls) -> "BridgeConfig":
        return cls(
            mission_root=getenv("MISSION_ROOT", "/workspace/missions"),
            nav_backend_mode=getenv("NAV_BACKEND_MODE", "mock").strip().lower(),
            valhalla_backend_mode=getenv("VALHALLA_BACKEND_MODE", "mock").strip().lower(),
            nav_backend_url=getenv("NAV_BACKEND_URL", "http://mock_nav_backend:8010"),
            valhalla_base_url=getenv("VALHALLA_BASE_URL", "http://mock_valhalla:8020"),
            allow_mission_override=_as_bool(getenv("ALLOW_MISSION_OVERRIDE"), default=False),
        )
