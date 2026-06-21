"""
使用高德地图 POI 搜索 API 批量采集景点数据并导入数据库
运行方式：python -m backend.crawler.import_pois --city 杭州
"""
from typing import Optional
import json
import argparse
import logging
import httpx
from backend.config import get_settings
from backend.db.database import import_all_models, SessionLocal
from backend.recommender.feature_utils import update_poi_feature_vectors

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)

settings = get_settings()

# 高德 POI 类型代码
# 完整列表：https://lbs.amap.com/api/webservice/guide/api/search
SEARCH_TASKS = [
    {"keywords": "",  "types": "110000", "label": "景区"},       # 风景名胜
    {"keywords": "",  "types": "050000", "label": "餐饮"},       # 餐饮服务
    {"keywords": "",  "types": "110200", "label": "文化场所"},   # 文化场所
    {"keywords": "",  "types": "110100", "label": "公园广场"},   # 公园广场
]


def search_amap_pois(city: str, keywords: str, types: str, page: int = 1) -> list:
    """调用高德 POI 搜索接口，返回原始 POI 列表"""
    params = {
        "key": settings.amap_key,
        "city": city,
        "citylimit": "true",
        "output": "json",
        "offset": 25,
        "page": page,
        "extensions": "all",
    }
    if keywords:
        params["keywords"] = keywords
    if types:
        params["types"] = types

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(f"{settings.amap_base_url}/place/text", params=params)
            resp.raise_for_status()
            data = resp.json()
        if data.get("status") != "1":
            logger.error(f"API 错误: {data.get('info')}")
            return []
        return data.get("pois", [])
    except Exception as e:
        logger.error(f"请求失败: {e}")
        return []


def parse_poi(raw: dict) -> Optional[dict]:
    """解析高德 POI 原始数据为系统格式"""
    try:
        loc = raw.get("location", "").split(",")
        if len(loc) != 2:
            return None
        lng, lat = float(loc[0]), float(loc[1])

        # 类型标签
        type_str = raw.get("type", "")
        type_tags = [t.strip() for t in type_str.split(";") if t.strip()][:3]

        # 评分（高德 biz_ext 里有，没有则默认 3.5）
        biz = raw.get("biz_ext") or {}
        rating = float(biz.get("rating") or 3.5)
        rating = max(1.0, min(5.0, rating))

        open_time = (biz.get("open_time") or "全天").strip() or "全天"

        return {
            "name": raw.get("name", "").strip(),
            "longitude": lng,
            "latitude": lat,
            "type_tags": type_tags,
            "rating": rating,
            "open_hours": open_time[:100],
            "max_capacity": 1000,
            "address": (raw.get("address") or "")[:200],
            "description": f"{raw.get('pname','')}{raw.get('cityname','')}{raw.get('adname','')}",
        }
    except Exception as e:
        logger.warning(f"解析失败: {e}")
        return None


def import_to_db(pois_data: list, db) -> int:
    """将解析后的 POI 数据导入数据库，跳过重复"""
    from backend.models.poi import POI
    count = 0
    for data in pois_data:
        if not data or not data["name"]:
            continue
        exists = db.query(POI).filter(POI.name == data["name"]).first()
        if exists:
            continue
        poi = POI(
            name=data["name"],
            longitude=data["longitude"],
            latitude=data["latitude"],
            type_tags=json.dumps(data["type_tags"], ensure_ascii=False),
            rating=data["rating"],
            open_hours=data["open_hours"],
            max_capacity=data["max_capacity"],
            address=data["address"],
            description=data["description"],
            needs_review=False,
        )
        db.add(poi)
        count += 1
    db.commit()
    return count


def run(city: str, pages: int = 2):
    if not settings.amap_key or settings.amap_key == "your_amap_api_key":
        logger.error("请先在 backend/.env 中配置 AMAP_KEY")
        return

    import_all_models()
    db = SessionLocal()

    total = 0
    for task in SEARCH_TASKS:
        logger.info(f"采集 [{task['label']}] 类型景点...")
        for page in range(1, pages + 1):
            raw_pois = search_amap_pois(city, task["keywords"], task["types"], page)
            if not raw_pois:
                break
            parsed = [parse_poi(p) for p in raw_pois]
            count = import_to_db([p for p in parsed if p], db)
            total += count
            logger.info(f"  第{page}页：新增 {count} 条")

    # 更新所有景点特征向量
    updated = update_poi_feature_vectors(db)
    db.close()
    logger.info(f"完成！共导入 {total} 个新景点，更新特征向量 {updated} 个")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="高德地图 POI 数据采集工具")
    parser.add_argument("--city", default="杭州", help="目标城市，如：杭州、北京、成都")
    parser.add_argument("--pages", type=int, default=2, help="每类景点采集页数（每页25条）")
    args = parser.parse_args()
    run(args.city, args.pages)
