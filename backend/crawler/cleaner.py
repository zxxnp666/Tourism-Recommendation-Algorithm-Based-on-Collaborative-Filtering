"""
数据清洗工具：广告过滤、重复去除、缺失字段填充
"""
import re
from typing import Optional

# 广告关键词正则（可按需扩展）
_AD_PATTERN = re.compile(
    r"(加微信|扫码|优惠券|点击领取|免费领|私信|wx[:：]|微信[:：]|"
    r"代购|刷单|兼职|招募|推广|广告|联系我|加我|vx[:：]|"
    r"http[s]?://|www\.|\.com|\.cn)",
    re.IGNORECASE,
)

# 重复字符检测（连续相同字符超过5个视为垃圾内容）
_REPEAT_PATTERN = re.compile(r"(.)\1{5,}")


def is_ad_comment(text: str) -> bool:
    """判断评论是否为广告或垃圾内容"""
    if not text or not text.strip():
        return True
    if _AD_PATTERN.search(text):
        return True
    if _REPEAT_PATTERN.search(text):
        return True
    return False


def clean_comment(text: str) -> Optional[str]:
    """清洗单条评论，返回 None 表示应丢弃"""
    if is_ad_comment(text):
        return None
    # 去除首尾空白
    cleaned = text.strip()
    # 去除多余空格
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned if cleaned else None


def fill_poi_defaults(raw: dict) -> dict:
    """
    填充 POI 数据缺失字段的默认值，并标记 needs_review。
    raw 为从 API 或爬虫获取的原始字典。
    """
    defaults = {
        "name": "",
        "longitude": 0.0,
        "latitude": 0.0,
        "type_tags": [],
        "rating": 3.0,
        "open_hours": "全天",
        "max_capacity": 1000,
        "address": "",
        "description": "",
    }

    filled = {**defaults, **{k: v for k, v in raw.items() if v is not None and v != ""}}

    # 如果关键字段缺失，标记为待审核
    needs_review = any(
        raw.get(field) in (None, "", 0, [])
        for field in ("name", "longitude", "latitude")
    )
    filled["needs_review"] = needs_review
    return filled
