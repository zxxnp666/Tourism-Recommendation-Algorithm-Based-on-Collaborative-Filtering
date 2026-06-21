"""
实时人数监测与拥挤度管理
- 拥挤度 = current_count / max_capacity
- 数据缓存至 Redis，TTL = 300 秒（5 分钟）
- 获取失败时使用历史均值降级
"""
import json
import logging
from datetime import datetime, timezone
from typing import Optional

from backend.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

CACHE_KEY_PREFIX = "crowding:"
TIMESTAMP_KEY_PREFIX = "crowding_ts:"


def compute_crowding_index(current_count: int, max_capacity: int) -> float:
    """计算拥挤度，max_capacity 为 0 时返回 0"""
    if max_capacity <= 0:
        return 0.0
    return round(min(current_count / max_capacity, 1.0), 4)


def update_crowding(poi_id: int, current_count: int, max_capacity: int, redis_client) -> dict:
    """
    更新景点拥挤度并写入 Redis 缓存。
    返回拥挤度数据字典。
    """
    crowding_index = compute_crowding_index(current_count, max_capacity)
    now = datetime.now(timezone.utc).isoformat()

    data = {
        "poi_id": poi_id,
        "current_count": current_count,
        "crowding_index": crowding_index,
        "updated_at": now,
        "is_estimated": False,
    }

    redis_client.setex(
        f"{CACHE_KEY_PREFIX}{poi_id}",
        settings.crowding_cache_ttl,
        json.dumps(data),
    )
    redis_client.setex(
        f"{TIMESTAMP_KEY_PREFIX}{poi_id}",
        settings.crowding_cache_ttl,
        now,
    )
    return data


def get_crowding(poi_id: int, redis_client, db_session=None) -> dict:
    """
    获取景点拥挤度。
    优先从 Redis 缓存读取；缓存不存在时从数据库历史均值降级。
    """
    cached = redis_client.get(f"{CACHE_KEY_PREFIX}{poi_id}")
    if cached:
        return json.loads(cached)

    # 降级：使用历史均值
    return _get_estimated_crowding(poi_id, db_session)


def _get_estimated_crowding(poi_id: int, db_session) -> dict:
    """从历史记录计算均值作为降级数据"""
    now = datetime.now(timezone.utc).isoformat()
    default = {
        "poi_id": poi_id,
        "current_count": 0,
        "crowding_index": 0.0,
        "updated_at": now,
        "is_estimated": True,
    }

    if db_session is None:
        return default

    try:
        from backend.models.crowding import CrowdingHistory
        records = (
            db_session.query(CrowdingHistory)
            .filter(CrowdingHistory.poi_id == poi_id)
            .order_by(CrowdingHistory.recorded_at.desc())
            .limit(20)
            .all()
        )
        if not records:
            return default

        avg_index = sum(r.crowding_index for r in records) / len(records)
        avg_count = int(sum(r.current_count for r in records) / len(records))
        return {
            "poi_id": poi_id,
            "current_count": avg_count,
            "crowding_index": round(avg_index, 4),
            "updated_at": now,
            "is_estimated": True,
        }
    except Exception as e:
        logger.error(f"获取历史拥挤度失败 poi_id={poi_id}: {e}")
        return default


def save_crowding_to_history(poi_id: int, current_count: int, crowding_index: float, db_session):
    """将拥挤度数据持久化到历史表"""
    from backend.models.crowding import CrowdingHistory
    record = CrowdingHistory(
        poi_id=poi_id,
        current_count=current_count,
        crowding_index=crowding_index,
        is_estimated=False,
    )
    db_session.add(record)
    db_session.commit()
