"""
高德地图 POI 搜索 API 封装
文档：https://lbs.amap.com/api/webservice/guide/api/search
"""
import json
import logging
from typing import List, Dict, Optional

import httpx

from backend.config import get_settings
from backend.crawler.cleaner import fill_poi_defaults

logger = logging.getLogger(__name__)
settings = get_settings()


def _parse_poi(raw_poi: dict) -> Optional[dict]:
    """将高德 API 返回的单个 POI 解析为系统内部格式"""
    try:
        location = raw_poi.get("location", "0,0").split(",")
        lng = float(location[0]) if len(location) == 2 else 0.0
        lat = float(location[1]) if len(location) == 2 else 0.0

        # type 字段形如 "风景名胜;公园广场;公园"，取第一级作为标签
        type_str = raw_poi.get("type", "")
        type_tags = [t.strip() for t in type_str.split(";") if t.strip()][:3]

        raw = {
            "name": raw_poi.get("name", ""),
            "longitude": lng,
            "latitude": lat,
            "type_tags": type_tags,
            "rating": float(raw_poi.get("biz_ext", {}).get("rating", 3.0) or 3.0),
            "open_hours": raw_poi.get("biz_ext", {}).get("open_time", "全天") or "全天",
            "max_capacity": 1000,  # 高德 API 不提供承载量，使用默认值
            "address": raw_poi.get("address", "") or "",
            "description": raw_poi.get("pname", "") + raw_poi.get("cityname", ""),
        }
        return fill_poi_defaults(raw)
    except Exception as e:
        logger.error(f"解析 POI 数据失败: {e}, 原始数据: {raw_poi}")
        return None


def search_pois(city: str, keywords: str, poi_type: str = "", page: int = 1) -> List[dict]:
    """
    调用高德地图 POI 搜索接口
    :param city: 城市名，如 "杭州"
    :param keywords: 搜索关键词
    :param poi_type: POI 类型代码（可选）
    :param page: 页码（每页25条）
    :return: 解析后的 POI 列表
    """
    if not settings.amap_key:
        logger.warning("未配置高德地图 API Key，跳过采集")
        return []

    params = {
        "key": settings.amap_key,
        "keywords": keywords,
        "city": city,
        "citylimit": "true",
        "output": "json",
        "offset": 25,
        "page": page,
        "extensions": "all",
    }
    if poi_type:
        params["types"] = poi_type

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(f"{settings.amap_base_url}/place/text", params=params)
            resp.raise_for_status()
            data = resp.json()

        if data.get("status") != "1":
            logger.error(f"高德 API 返回错误: {data.get('info')}")
            return []

        pois = data.get("pois", [])
        results = []
        for raw_poi in pois:
            parsed = _parse_poi(raw_poi)
            if parsed:
                results.append(parsed)
        return results

    except httpx.HTTPError as e:
        logger.error(f"高德地图 API 请求失败: {e}")
        return []
    except (json.JSONDecodeError, KeyError) as e:
        logger.error(f"高德地图 API 响应解析失败: {e}")
        return []


def import_pois_to_db(city: str, keywords: str, db_session) -> int:
    """
    采集 POI 数据并导入数据库，返回成功导入的条数
    """
    from backend.models.poi import POI

    pois_data = search_pois(city, keywords)
    if not pois_data:
        return 0

    count = 0
    for poi_data in pois_data:
        # 避免重复导入
        exists = db_session.query(POI).filter(POI.name == poi_data["name"]).first()
        if exists:
            continue
        poi = POI(
            name=poi_data["name"],
            longitude=poi_data["longitude"],
            latitude=poi_data["latitude"],
            type_tags=json.dumps(poi_data["type_tags"], ensure_ascii=False),
            rating=poi_data["rating"],
            open_hours=poi_data["open_hours"],
            max_capacity=poi_data["max_capacity"],
            address=poi_data["address"],
            description=poi_data["description"],
            needs_review=poi_data["needs_review"],
        )
        db_session.add(poi)
        count += 1

    db_session.commit()
    logger.info(f"成功导入 {count} 条 POI 数据（城市：{city}，关键词：{keywords}）")
    return count
