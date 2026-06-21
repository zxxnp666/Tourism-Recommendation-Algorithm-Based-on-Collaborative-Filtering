"""
内容过滤推荐（余弦相似度）
用于冷启动：新用户行为数据不足时，基于偏好类型匹配景点
"""
import json
import logging
from typing import List, Tuple

from backend.recommender.feature_utils import (
    build_user_interest_vector,
    compute_cosine_similarity,
)

logger = logging.getLogger(__name__)


def recommend_by_content(
    user_poi_types: List[str],
    ratings_map: dict,
    pois: list,
    top_n: int = 20,
) -> List[Tuple[int, float]]:
    """
    基于内容过滤推荐景点。
    :param user_poi_types: 用户偏好类型列表
    :param ratings_map: {poi_type: avg_score}，用于构建用户兴趣向量
    :param pois: POI ORM 对象列表
    :param top_n: 返回 Top-N 景点
    :return: [(poi_id, similarity_score), ...] 降序
    """
    if not user_poi_types and not ratings_map:
        # 无任何偏好信息，按评分降序返回
        sorted_pois = sorted(pois, key=lambda p: p.rating, reverse=True)
        return [(p.id, p.rating / 5.0) for p in sorted_pois[:top_n]]

    user_vec = build_user_interest_vector(user_poi_types, ratings_map)

    results = []
    for poi in pois:
        try:
            fv = json.loads(poi.feature_vector) if isinstance(poi.feature_vector, str) else poi.feature_vector
            if not fv:
                continue
            sim = compute_cosine_similarity(user_vec, fv)
            results.append((poi.id, sim))
        except (json.JSONDecodeError, TypeError) as e:
            logger.warning(f"景点 {poi.id} 特征向量解析失败: {e}")
            continue

    results.sort(key=lambda x: x[1], reverse=True)
    return results[:top_n]


def get_ratings_map_from_db(user_id: int, db_session) -> dict:
    """
    从数据库计算用户对各景点类型的平均评分。
    返回 {poi_type: avg_score}
    """
    import json
    from backend.models.rating import Rating
    from backend.models.poi import POI

    ratings = (
        db_session.query(Rating, POI)
        .join(POI, Rating.poi_id == POI.id)
        .filter(Rating.user_id == user_id)
        .all()
    )

    type_scores: dict = {}
    type_counts: dict = {}
    for rating, poi in ratings:
        tags = json.loads(poi.type_tags) if isinstance(poi.type_tags, str) else poi.type_tags
        for tag in tags:
            type_scores[tag] = type_scores.get(tag, 0.0) + rating.score
            type_counts[tag] = type_counts.get(tag, 0) + 1

    return {t: type_scores[t] / type_counts[t] for t in type_scores}
