from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.models.poi import POI
from backend.schemas.poi import POIResponse, POIListResponse

router = APIRouter(prefix="/api/poi", tags=["景点"])


@router.get("/list", response_model=POIListResponse)
def list_pois(
    keyword: str = Query(default="", description="按名称搜索"),
    poi_type: str = Query(default="", description="按类型筛选，如：美食、景区"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(POI)
    if keyword:
        query = query.filter(POI.name.contains(keyword))
    if poi_type:
        # type_tags 存储为 JSON 字符串，用 LIKE 做简单匹配
        query = query.filter(POI.type_tags.contains(poi_type))

    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return POIListResponse(total=total, items=items)


@router.get("/{poi_id}", response_model=POIResponse)
def get_poi(poi_id: int, db: Session = Depends(get_db)):
    poi = db.query(POI).filter(POI.id == poi_id).first()
    if not poi:
        raise HTTPException(status_code=404, detail="景点不存在")
    return poi
