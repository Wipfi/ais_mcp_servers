from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class PoseModel(BaseModel):
    x: float
    y: float
    yaw: float = 0.0
    frame_id: str = "map"


class GoalModel(PoseModel):
    planner_id: str | None = None
    controller_id: str | None = None
    behavior_tree: str | None = None


class TracePointModel(BaseModel):
    lat: float
    lon: float
    timestamp: float | None = None


class ToolSpec(BaseModel):
    name: str
    description: str
    input_schema: dict[str, Any] = Field(default_factory=dict)


class ToolCallRequest(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolCallResponse(BaseModel):
    tool: str
    ok: bool = True
    result: dict[str, Any] = Field(default_factory=dict)


class ResourceResponse(BaseModel):
    uri: str
    ok: bool = True
    result: dict[str, Any] = Field(default_factory=dict)


class WaypointModel(BaseModel):
    name: str
    lat: float
    lon: float
    waypoint_class: int = Field(alias="class")

    model_config = {"populate_by_name": True}
