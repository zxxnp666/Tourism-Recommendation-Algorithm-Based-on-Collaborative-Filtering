"""
批量采集全国主要城市景点数据
运行方式：python -m backend.crawler.import_all_cities
"""
import time
import logging
from backend.crawler.import_pois import run

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)

# 全国主要旅游城市（34个省级行政区主要城市 + 热门旅游城市）
CITIES = [
    # 直辖市
    "北京", "上海", "天津", "重庆",
    # 华东
    "杭州", "南京", "苏州", "无锡", "宁波", "温州", "绍兴", "扬州",
    "合肥", "黄山", "福州", "厦门", "泉州",
    # 华南
    "广州", "深圳", "珠海", "佛山", "东莞", "惠州",
    "南宁", "桂林", "海口", "三亚",
    # 华中
    "武汉", "长沙", "张家界", "郑州", "洛阳",
    # 华北
    "石家庄", "太原", "呼和浩特", "大同", "承德",
    # 东北
    "沈阳", "大连", "长春", "哈尔滨",
    # 西南
    "成都", "重庆", "贵阳", "昆明", "丽江", "大理", "西双版纳",
    "拉萨",
    # 西北
    "西安", "兰州", "西宁", "银川", "乌鲁木齐", "敦煌",
    # 其他热门
    "青岛", "济南", "烟台", "威海", "徐州",
    "南昌", "景德镇",
    "襄阳", "宜昌",
]


def main():
    total_cities = len(CITIES)
    logger.info(f"开始采集 {total_cities} 个城市的景点数据...")

    for i, city in enumerate(CITIES, 1):
        logger.info(f"[{i}/{total_cities}] 采集城市：{city}")
        try:
            run(city, pages=2)
        except Exception as e:
            logger.error(f"城市 {city} 采集失败: {e}")
        # 避免请求过快被限流
        time.sleep(1)

    logger.info("全部城市采集完成！")


if __name__ == "__main__":
    main()
