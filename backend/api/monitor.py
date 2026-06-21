from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.db.database import get_db
from backend.models.poi import POI
from backend.monitor.crowding import get_crowding, update_crowding, save_crowding_to_history
from backend.api.deps import get_redis

router = APIRouter(prefix="/api/monitor", tags=["实时监测"])


class CrowdingResponse(BaseModel):
    poi_id: int
    current_count: int
    crowding_index: float
    is_crowded: bool          # crowding_index > 0.8
    updated_at: str
    is_estimated: bool


class UpdateCrowdingRequest(BaseModel):
    current_count: int


@router.get("/crowding/{poi_id}", response_model=CrowdingResponse)
def get_poi_crowding(
    poi_id: int,
    db: Session = Depends(get_db),
    redis=Depends(get_redis),
):
    poi = db.query(POI).filter(POI.id == poi_id).first()
    if not poi:
        raise HTTPException(status_code=404, detail="景点不存在")

    data = get_crowding(poi_id, redis, db_session=db)
    return CrowdingResponse(
        poi_id=data["poi_id"],
        current_count=data["current_count"],
        crowding_index=data["crowding_index"],
        is_crowded=data["crowding_index"] > 0.8,
        updated_at=data["updated_at"],
        is_estimated=data["is_estimated"],
    )


@router.post("/crowding/{poi_id}/update", response_model=CrowdingResponse)
def update_poi_crowding(
    poi_id: int,
    body: UpdateCrowdingRequest,
    db: Session = Depends(get_db),
    redis=Depends(get_redis),
):
    """更新景点实时人数（供内部服务或管理员调用）"""
    poi = db.query(POI).filter(POI.id == poi_id).first()
    if not poi:
        raise HTTPException(status_code=404, detail="景点不存在")

    data = update_crowding(poi_id, body.current_count, poi.max_capacity, redis)
    save_crowding_to_history(poi_id, body.current_count, data["crowding_index"], db)

    return CrowdingResponse(
        poi_id=data["poi_id"],
        current_count=data["current_count"],
        crowding_index=data["crowding_index"],
        is_crowded=data["crowding_index"] > 0.8,
        updated_at=data["updated_at"],
        is_estimated=data["is_estimated"],
    )


@router.get("/crowding/batch")
def get_batch_crowding(
    poi_ids: str,   # 逗号分隔，如 "1,2,3"
    db: Session = Depends(get_db),
    redis=Depends(get_redis),
):
    """批量获取多个景点的拥挤度"""
    try:
        ids = [int(i.strip()) for i in poi_ids.split(",") if i.strip()]
    except ValueError:
        raise HTTPException(status_code=400, detail="poi_ids 格式错误，应为逗号分隔的整数")

    result = {}
    for poi_id in ids:
        data = get_crowding(poi_id, redis, db_session=db)
        result[poi_id] = {
            "crowding_index": data["crowding_index"],
            "is_crowded": data["crowding_index"] > 0.8,
            "is_estimated": data["is_estimated"],
        }
    return result
