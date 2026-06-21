"""
景点特征向量构建与归一化工具
"""
import json
from typing import List

import numpy as np

# 系统支持的景点类型标签（顺序固定，用于 one-hot 编码）
POI_TYPE_LABELS = [
    "景区", "自然风光", "历史文化", "宗教", "演艺",
    "美食", "餐厅", "小吃", "民宿", "购物",
]


def build_feature_vector(type_tags: List[str], rating: float) -> List[float]:
    """
    根据景点类型标签和评分构建原始特征向量。
    向量结构：[one-hot 类型编码(10维), 归一化评分(1维)] 共 11 维
    """
    one_hot = [1.0 if label in type_tags else 0.0 for label in POI_TYPE_LABELS]
    normalized_rating = (rating - 1.0) / 4.0  # 将 1-5 映射到 0-1
    return one_hot + [normalized_rating]


def normalize_vector(vector: List[float]) -> List[float]:
    """
    对特征向量进行 L2 归一化，使其模长为 1。
    若向量为零向量则原样返回。
    """
    arr = np.array(vector, dtype=float)
    norm = np.linalg.norm(arr)
    if norm == 0:
        return vector
    return (arr / norm).tolist()


def build_normalized_feature_vector(type_tags: List[str], rating: float) -> List[float]:
    """构建并归一化景点特征向量（对外主接口）"""
    raw = build_feature_vector(type_tags, rating)
    return normalize_vector(raw)


def compute_cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """
    计算两个向量的余弦相似度，结果在 [-1, 1] 之间。
    维度不同时截断到较短的长度。
    """
    a = np.array(vec_a, dtype=float)
    b = np.array(vec_b, dtype=float)
    # 维度对齐：截断到较短的长度
    min_len = min(len(a), len(b))
    a, b = a[:min_len], b[:min_len]
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def build_user_interest_vector(poi_types: List[str], ratings_map: dict) -> List[float]:
    """
    根据用户偏好类型和历史评分构建用户兴趣向量。
    ratings_map: {poi_type: avg_score}
    """
    vector = []
    for label in POI_TYPE_LABELS:
        if label in poi_types:
            score = ratings_map.get(label, 4.0)
            vector.append((score - 1.0) / 4.0)
        else:
            vector.append(0.0)
    # 补充一个整体评分均值维度
    avg = sum(ratings_map.values()) / len(ratings_map) if ratings_map else 3.0
    vector.append((avg - 1.0) / 4.0)
    return normalize_vector(vector)


def update_poi_feature_vectors(db_session) -> int:
    """
    批量更新数据库中所有景点的特征向量（归一化后存储）。
    返回更新的景点数量。
    """
    from backend.models.poi import POI

    pois = db_session.query(POI).all()
    count = 0
    for poi in pois:
        type_tags = json.loads(poi.type_tags) if isinstance(poi.type_tags, str) else poi.type_tags
        fv = build_normalized_feature_vector(type_tags, poi.rating)
        poi.feature_vector = json.dumps(fv)
        count += 1
    db_session.commit()
    return count
