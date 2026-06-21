import json
from typing import List, Optional
from pydantic import BaseModel, field_validator


class POIResponse(BaseModel):
    id: int
    name: str
    longitude: float
    latitude: float
    type_tags: List[str]
    rating: float
    open_hours: str
    max_capacity: int
    address: str
    description: str
    needs_review: bool

    model_config = {"from_attributes": True}

    @field_validator("type_tags", mode="before")
    @classmethod
    def parse_type_tags(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v


class POIListResponse(BaseModel):
    total: int
    items: List[POIResponse]
