import json
import logging
import math
from typing import List, Tuple

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.models.user import User, UserPreference
from backend.models.poi import POI
from backend.api.deps import get_current_user, get_redis
from backend.recommender.engine import recommend_pois
from backend.route_planner.weight import compute_node_weight
from backend.route_planner.bfs_planner import bfs_generate_routes, haversine_distance
from backend.schemas.route import RouteRequest, RouteDetail, RoutesResponse, POIInRoute

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/recommend", tags=["路线推荐"])

ROUTE_TYPE_LABELS = {
    "food": "美食探索",
    "scenic": "景点游览",
    "composite": "复合体验",
}


def _get_crowding_index(poi_id: int, redis_client) -> float:
    """从 Redis 获取景点拥挤度，不存在则返回 0"""
    try:
        val = redis_client.get(f"crowding:{poi_id}")
        return float(val) if val else 0.0
    except Exception:
        return 0.0


def _build_candidates(
    poi_score_pairs: List[Tuple[int, float]],
    poi_map: dict,
    redis_client,
    filter_tags: List[str] = None,
) -> List[dict]:
    """将推荐结果转换为 BFS 候选景点格式，可按类型标签过滤"""
    candidates = []
    for poi_id, score in poi_score_pairs:
        poi = poi_map.get(poi_id)
        if not poi:
            continue
        tags = json.loads(poi.type_tags) if isinstance(poi.type_tags, str) else poi.type_tags

        if filter_tags and not any(t in tags for t in filter_tags):
            continue

        crowding = _get_crowding_index(poi_id, redis_client)
        node_weight = compute_node_weight(
            interest_score=score,
            travel_time_minutes=0.0,  # 起始节点无交通时间
            cost=0.0,
            crowding_index=crowding,
        )
        candidates.append({
            "id": poi.id,
            "name": poi.name,
            "latitude": poi.latitude,
            "longitude": poi.longitude,
            "type_tags": tags,
            "rating": poi.rating,
            "open_hours": poi.open_hours,
            "address": poi.address,
            "interest_score": score,
            "crowding_index": crowding,
            "cost": 0.0,
            "node_weight": node_weight,
            "travel_minutes": 0.0,
        })
    return candidates


def _calc_route_stats(route: List[dict], travel_mode: str) -> Tuple[float, float, float]:
    """计算路线总距离、预计时长、费用估算"""
    total_dist = 0.0
    total_time = 0.0
    for i in range(1, len(route)):
        d = haversine_distance(
            route[i - 1]["latitude"], route[i - 1]["longitude"],
            route[i]["latitude"], route[i]["longitude"],
        )
        total_dist += d
        total_time += route[i].get("travel_minutes", 0.0) / 60.0

    # 每个景点平均游览 1.5 小时
    total_time += len(route) * 1.5
    # 简单费用估算：每个景点 50 元
    total_cost = len(route) * 50.0
    return round(total_dist, 2), round(total_time, 2), round(total_cost, 2)


@router.post("/routes", response_model=RoutesResponse)
def generate_routes(
    body: RouteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    redis=Depends(get_redis),
):
    # 1. 按城市过滤景点，再获取推荐列表
    city_pois = db.query(POI).filter(POI.address.contains(body.city)).limit(100).all()
    if not city_pois:
        # 城市无数据时用全部景点兜底
        city_pois = db.query(POI).limit(50).all()

    city_poi_ids = {p.id for p in city_pois}
    poi_score_pairs_all, strategy = recommend_pois(current_user.id, db, top_n=100)
    # 只保留该城市的景点
    poi_score_pairs = [(pid, score) for pid, score in poi_score_pairs_all if pid in city_poi_ids]
    if not poi_score_pairs:
        poi_score_pairs = [(p.id, p.rating / 5.0) for p in city_pois]

    # 2. 构建 poi_map
    all_poi_ids = [pid for pid, _ in poi_score_pairs]
    pois = db.query(POI).filter(POI.id.in_(all_poi_ids)).all() if all_poi_ids else city_pois
    poi_map = {p.id: p for p in pois}

    # 获取用户出行方式
    pref = db.query(UserPreference).filter(UserPreference.user_id == current_user.id).first()
    travel_mode = pref.travel_mode if pref else "步行"

    # 3. 生成三类路线
    food_tags = ["美食", "餐厅", "小吃"]
    scenic_tags = ["景区", "自然风光", "历史文化", "宗教", "演艺"]

    food_candidates = _build_candidates(poi_score_pairs, poi_map, redis, filter_tags=food_tags)[:15]
    scenic_candidates = _build_candidates(poi_score_pairs, poi_map, redis, filter_tags=scenic_tags)[:15]
    composite_candidates = _build_candidates(poi_score_pairs, poi_map, redis)[:20]

    # 候选不足时用全量兜底
    if len(food_candidates) < 2:
        food_candidates = _build_candidates(poi_score_pairs, poi_map, redis)
    if len(scenic_candidates) < 2:
        scenic_candidates = _build_candidates(poi_score_pairs, poi_map, redis)

    max_pois = min(body.trip_days * 4, 8)

    food_routes = bfs_generate_routes(food_candidates, max_pois=max_pois, max_routes=1, travel_mode=travel_mode)
    scenic_routes = bfs_generate_routes(scenic_candidates, max_pois=max_pois, max_routes=1, travel_mode=travel_mode)
    composite_routes = bfs_generate_routes(composite_candidates, max_pois=max_pois, max_routes=1, travel_mode=travel_mode)

    def _to_route_detail(route_list: List[List[dict]], route_type: str) -> RouteDetail:
        route = route_list[0] if route_list else []
        dist, duration, cost = _calc_route_stats(route, travel_mode)
        return RouteDetail(
            route_type=route_type,
            route_type_label=ROUTE_TYPE_LABELS[route_type],
            poi_sequence=[POIInRoute(**p) for p in route],
            total_distance=dist,
            estimated_duration=duration,
            estimated_cost=cost,
        )

    routes = [
        _to_route_detail(food_routes, "food"),
        _to_route_detail(scenic_routes, "scenic"),
        _to_route_detail(composite_routes, "composite"),
    ]

    return RoutesResponse(strategy=strategy, routes=routes)
