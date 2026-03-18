from __future__ import annotations

from typing import Any, Awaitable, Callable

from fastapi import FastAPI, HTTPException

from .adapters.nav_adapter_mock import MockNavAdapter
from .adapters.nav_adapter_ros import RosNavAdapter
from .adapters.valhalla_adapter_http import HttpValhallaAdapter
from .adapters.valhalla_adapter_mock import MockValhallaAdapter
from .config import BridgeConfig
from .mission_root import mission_paths
from .models import ResourceResponse, ToolCallRequest, ToolCallResponse
from .resources import mission_resources, state_resources
from .tools import mission_tools, nav_tools, valhalla_tools


ToolHandler = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class BridgeService:
    def __init__(self, config: BridgeConfig) -> None:
        self.config = config
        self.mission_paths = mission_paths(config.mission_root)
        self.nav_adapter = self._create_nav_adapter()
        self.valhalla_adapter = self._create_valhalla_adapter()
        self.last_valhalla_route: dict[str, Any] | None = None
        self.tool_specs = nav_tools.tool_specs() + mission_tools.tool_specs() + valhalla_tools.tool_specs()
        self.tool_handlers: dict[str, ToolHandler] = {
            "get_robot_status": lambda args: nav_tools.run_tool("get_robot_status", args, self.nav_adapter),
            "get_geo_pose_history": lambda args: nav_tools.run_tool("get_geo_pose_history", args, self.nav_adapter),
            "get_current_pose": lambda args: nav_tools.run_tool("get_current_pose", args, self.nav_adapter),
            "validate_goal": lambda args: nav_tools.run_tool("validate_goal", args, self.nav_adapter),
            "navigate_to_pose": lambda args: nav_tools.run_tool("navigate_to_pose", args, self.nav_adapter),
            "cancel_navigation": lambda args: nav_tools.run_tool("cancel_navigation", args, self.nav_adapter),
            "get_navigation_status": lambda args: nav_tools.run_tool("get_navigation_status", args, self.nav_adapter),
            "decompose_route_to_navigation_skills": lambda args: nav_tools.run_tool(
                "decompose_route_to_navigation_skills",
                args,
                self.nav_adapter,
            ),
            "execute_navigation_skill": lambda args: nav_tools.run_tool("execute_navigation_skill", args, self.nav_adapter),
            "compute_path": lambda args: nav_tools.run_tool("compute_path", args, self.nav_adapter),
            "clear_local_costmap": lambda args: nav_tools.run_tool("clear_local_costmap", args, self.nav_adapter),
            "clear_global_costmap": lambda args: nav_tools.run_tool("clear_global_costmap", args, self.nav_adapter),
            "submit_gpx_mission": lambda args: mission_tools.run_tool(
                "submit_gpx_mission",
                args,
                str(self.mission_paths.root),
                self.nav_adapter,
                allow_override=self.config.allow_mission_override,
            ),
            "get_mission_status": lambda args: mission_tools.run_tool("get_mission_status", args, str(self.mission_paths.root), self.nav_adapter),
            "list_missions": lambda args: mission_tools.run_tool("list_missions", args, str(self.mission_paths.root), self.nav_adapter),
            "cancel_mission": lambda args: mission_tools.run_tool("cancel_mission", args, str(self.mission_paths.root), self.nav_adapter),
            "replan_from_diff": lambda args: mission_tools.run_tool("replan_from_diff", args, str(self.mission_paths.root), self.nav_adapter),
            "get_diff_summary": lambda args: mission_tools.run_tool("get_diff_summary", args, str(self.mission_paths.root), self.nav_adapter),
            "resolve_place_name": self._wrap_valhalla("resolve_place_name"),
            "route_between_points": self._wrap_valhalla("route_between_points"),
            "locate_point_on_map": self._wrap_valhalla("locate_point_on_map"),
            "match_gps_trace": self._wrap_valhalla("match_gps_trace"),
            "get_travel_time_matrix": self._wrap_valhalla("get_travel_time_matrix"),
        }

    def _create_nav_adapter(self) -> Any:
        if self.config.nav_backend_mode == "real":
            return RosNavAdapter()
        return MockNavAdapter(self.config.nav_backend_url)

    def _create_valhalla_adapter(self) -> Any:
        if self.config.valhalla_backend_mode == "direct":
            return MockValhallaAdapter()
        return HttpValhallaAdapter(self.config.valhalla_base_url)

    def _wrap_valhalla(self, name: str) -> ToolHandler:
        async def _handler(arguments: dict[str, Any]) -> dict[str, Any]:
            result = await valhalla_tools.run_tool(name, arguments, self.valhalla_adapter)
            if name == "route_between_points":
                self.last_valhalla_route = result
            return result

        return _handler

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        handler = self.tool_handlers.get(tool_name)
        if handler is None:
            raise KeyError(tool_name)
        return await handler(arguments)

    async def resolve_resource(self, uri: str) -> dict[str, Any]:
        if uri.startswith("nav://"):
            return await state_resources.resolve(uri, self.nav_adapter)
        if uri.startswith("mission://"):
            return mission_resources.resolve(uri, str(self.mission_paths.root))
        if uri == "valhalla://last/route":
            return self.last_valhalla_route or {"message": "no route has been requested yet"}
        raise KeyError(uri)


def create_app(config: BridgeConfig | None = None) -> FastAPI:
    cfg = config or BridgeConfig.from_env()
    service = BridgeService(cfg)
    app = FastAPI(title="ais_mcp_bridge", version="0.1.0")

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "mission_root": str(service.mission_paths.root),
            "nav_backend_mode": cfg.nav_backend_mode,
            "valhalla_backend_mode": cfg.valhalla_backend_mode,
        }

    @app.get("/tools")
    async def list_tools() -> dict[str, Any]:
        return {"tools": [tool.model_dump() for tool in service.tool_specs]}

    @app.post("/tools/{tool_name}", response_model=ToolCallResponse)
    async def call_tool(tool_name: str, request: ToolCallRequest) -> ToolCallResponse:
        try:
            result = await service.call_tool(tool_name, request.arguments)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"unknown tool: {tool_name}") from exc
        return ToolCallResponse(tool=tool_name, result=result)

    @app.get("/resources", response_model=ResourceResponse)
    async def get_resource(uri: str) -> ResourceResponse:
        try:
            result = await service.resolve_resource(uri)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"unknown resource: {uri}") from exc
        return ResourceResponse(uri=uri, result=result)

    return app


app = create_app()
