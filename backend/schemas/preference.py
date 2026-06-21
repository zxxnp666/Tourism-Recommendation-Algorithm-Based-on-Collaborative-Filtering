import json
from typing import List
from pydantic import BaseModel, field_validator, Field


class PreferenceSaveRequest(BaseModel):
    poi_types: List[str] = Field(default_factory=list, description="偏好景点类型，如['美食','景区']")
    travel_mode: str = Field(default="步行", description="出行方式：步行/驾车/公交")
    budget: float = Field(default=500.0, ge=0, description="每日预算（元）")
    trip_days: int = Field(default=1, ge=1, le=30, description="行程天数")

    @field_validator("travel_mode")
    @classmethod
    def validate_travel_mode(cls, v: str) -> str:
        allowed = {"步行", "驾车", "公交"}
        if v not in allowed:
            raise ValueError(f"出行方式必须是：{allowed}")
        return v


class PreferenceResponse(BaseModel):
    poi_types: List[str]
    travel_mode: str
    budget: float
    trip_days: int

    model_config = {"from_attributes": True}

    @field_validator("poi_types", mode="before")
    @classmethod
    def parse_poi_types(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v


class RateRequest(BaseModel):
    poi_id: int
    score: float = Field(..., ge=1.0, le=5.0, description="评分 1.0-5.0")


class FavoriteRequest(BaseModel):
    poi_id: int
