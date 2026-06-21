"""
推荐引擎主入口：冷启动策略路由
- 行为数据 < COLD_START_THRESHOLD 条 → 内容过滤
- 行为数据 >= COLD_START_THRESHOLD 条 → 协同过滤（SVD++）
"""
import json
import logging
from typing import List, Tuple

from backend.config import get_settings
from backend.recommender.collaborative import predict_scores
from backend.recommender.content_based import recommend_by_content, get_ratings_map_from_db

logger = logging.getLogger(__name__)
settings = get_settings()


def get_user_rating_count(user_id: int, db_session) -> int:
    """获取用户历史评分条数"""
    from backend.models.rating import Rating
    return db_session.query(Rating).filter(Rating.user_id == user_id).count()


def recommend_pois(
    user_id: int,
    db_session,
    top_n: int = 20,
) -> Tuple[List[Tuple[int, float]], str]:
    """
    为用户推荐景点，自动选择策略。
    返回 ([(poi_id, score), ...], strategy_used)
    strategy_used: "collaborative" 或 "content_based"
    """
    from backend.models.poi import POI
    from backend.models.user import UserPreference

    rating_count = get_user_rating_count(user_id, db_session)
    all_pois = db_session.query(POI).all()
    all_poi_ids = [p.id for p in all_pois]

    if rating_count >= settings.cold_start_threshold:
        # 协同过滤
        logger.info(f"用户 {user_id} 使用协同过滤（评分数={rating_count}）")
        results = predict_scores(user_id, all_poi_ids)
        if results:
            return results[:top_n], "collaborative"
        # 协同过滤无结果（模型未训练）时降级
        logger.warning(f"用户 {user_id} 协同过滤无结果，降级为内容过滤")

    # 内容过滤（冷启动或降级）
    logger.info(f"用户 {user_id} 使用内容过滤（评分数={rating_count}）")
    pref = db_session.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    poi_types = json.loads(pref.poi_types) if pref and pref.poi_types else []
    ratings_map = get_ratings_map_from_db(user_id, db_session)

    results = recommend_by_content(poi_types, ratings_map, all_pois, top_n=top_n)
    return results, "content_based"
