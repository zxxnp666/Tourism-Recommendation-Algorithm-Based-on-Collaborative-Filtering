from typing import List
from pydantic import BaseModel, Field


class RouteRequest(BaseModel):
    city: str = Field(..., description="目的地城市，如：杭州")
    trip_days: int = Field(default=1, ge=1, le=7)


class POIInRoute(BaseModel):
    id: int
    name: str
    longitude: float
    latitude: float
    type_tags: List[str]
    rating: float
    open_hours: str
    address: str
    node_weight: float
    travel_minutes: float = 0.0
    crowding_index: float = 0.0


class RouteDetail(BaseModel):
    route_type: str          # food / scenic / composite
    route_type_label: str    # 美食探索 / 景点游览 / 复合体验
    poi_sequence: List[POIInRoute]
    total_distance: float    # km
    estimated_duration: float  # 小时
    estimated_cost: float    # 元


class RoutesResponse(BaseModel):
    strategy: str            # collaborative / content_based
    routes: List[RouteDetail]
