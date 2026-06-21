import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.models.user import User, UserPreference, Favorite
from backend.models.poi import POI
from backend.models.rating import Rating
from backend.schemas.preference import (
    PreferenceSaveRequest, PreferenceResponse,
    RateRequest, FavoriteRequest,
)
from backend.api.deps import get_current_user

router = APIRouter(prefix="/api/preference", tags=["偏好"])


@router.post("/save", response_model=PreferenceResponse)
def save_preference(
    body: PreferenceSaveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pref = db.query(UserPreference).filter(UserPreference.user_id == current_user.id).first()
    if pref:
        pref.poi_types = json.dumps(body.poi_types, ensure_ascii=False)
        pref.travel_mode = body.travel_mode
        pref.budget = body.budget
        pref.trip_days = body.trip_days
    else:
        pref = UserPreference(
            user_id=current_user.id,
            poi_types=json.dumps(body.poi_types, ensure_ascii=False),
            travel_mode=body.travel_mode,
            budget=body.budget,
            trip_days=body.trip_days,
        )
        db.add(pref)
    db.commit()
    db.refresh(pref)
    return pref


@router.get("/me", response_model=PreferenceResponse)
def get_my_preference(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pref = db.query(UserPreference).filter(UserPreference.user_id == current_user.id).first()
    if not pref:
        # 返回默认偏好
        return PreferenceResponse(poi_types=[], travel_mode="步行", budget=500.0, trip_days=1)
    return pref


@router.post("/rate")
def rate_poi(
    body: RateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    poi = db.query(POI).filter(POI.id == body.poi_id).first()
    if not poi:
        raise HTTPException(status_code=404, detail="景点不存在")

    existing = db.query(Rating).filter(
        Rating.user_id == current_user.id,
        Rating.poi_id == body.poi_id,
    ).first()

    if existing:
        existing.score = body.score
    else:
        db.add(Rating(user_id=current_user.id, poi_id=body.poi_id, score=body.score))
    db.commit()
    return {"message": "评分成功", "poi_id": body.poi_id, "score": body.score}


@router.post("/favorite")
def toggle_favorite(
    body: FavoriteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    poi = db.query(POI).filter(POI.id == body.poi_id).first()
    if not poi:
        raise HTTPException(status_code=404, detail="景点不存在")

    existing = db.query(Favorite).filter(
        Favorite.user_id == current_user.id,
        Favorite.poi_id == body.poi_id,
    ).first()

    if existing:
        db.delete(existing)
        db.commit()
        return {"message": "已取消收藏", "favorited": False}
    else:
        db.add(Favorite(user_id=current_user.id, poi_id=body.poi_id))
        db.commit()
        return {"message": "收藏成功", "favorited": True}


@router.get("/favorites")
def get_favorites(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    favs = db.query(Favorite).filter(Favorite.user_id == current_user.id).all()
    return {"poi_ids": [f.poi_id for f in favs]}
