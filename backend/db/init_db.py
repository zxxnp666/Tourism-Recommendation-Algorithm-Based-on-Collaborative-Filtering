"""
数据库初始化脚本
运行方式：python -m backend.db.init_db
"""
import json
from backend.db.database import engine, Base

# 导入所有模型，确保 Base.metadata 包含全部表定义
from backend.models.user import User, UserPreference, Favorite
from backend.models.poi import POI
from backend.models.rating import Rating
from backend.models.crowding import CrowdingHistory
from backend.models.route import RouteRecord


def init_db():
    print("正在创建数据库表...")
    Base.metadata.create_all(bind=engine)
    print("数据库表创建完成。")


def seed_sample_pois():
    """插入示例景点数据，方便开发调试"""
    from backend.db.database import SessionLocal
    db = SessionLocal()
    try:
        if db.query(POI).count() > 0:
            print("景点数据已存在，跳过初始化。")
            return

        sample_pois = [
            POI(
                name="西湖",
                longitude=120.1551,
                latitude=30.2461,
                type_tags=json.dumps(["景区", "自然风光"]),
                rating=4.8,
                open_hours="全天",
                max_capacity=50000,
                feature_vector=json.dumps([]),
                address="浙江省杭州市西湖区",
                description="中国著名风景区，世界文化遗产",
            ),
            POI(
                name="楼外楼",
                longitude=120.1480,
                latitude=30.2530,
                type_tags=json.dumps(["美食", "餐厅"]),
                rating=4.5,
                open_hours="10:00-21:00",
                max_capacity=300,
                feature_vector=json.dumps([]),
                address="浙江省杭州市西湖区孤山路30号",
                description="百年老字号，杭帮菜代表",
            ),
            POI(
                name="灵隐寺",
                longitude=120.1014,
                latitude=30.2408,
                type_tags=json.dumps(["景区", "历史文化", "宗教"]),
                rating=4.6,
                open_hours="07:00-18:00",
                max_capacity=10000,
                feature_vector=json.dumps([]),
                address="浙江省杭州市西湖区灵隐路法云弄1号",
                description="中国著名佛教寺院",
            ),
            POI(
                name="知味观",
                longitude=120.1663,
                latitude=30.2571,
                type_tags=json.dumps(["美食", "小吃", "餐厅"]),
                rating=4.3,
                open_hours="09:00-21:00",
                max_capacity=200,
                feature_vector=json.dumps([]),
                address="浙江省杭州市上城区仁和路83号",
                description="杭州传统小吃集散地",
            ),
            POI(
                name="宋城景区",
                longitude=120.0820,
                latitude=30.1950,
                type_tags=json.dumps(["景区", "历史文化", "演艺"]),
                rating=4.4,
                open_hours="09:00-21:30",
                max_capacity=20000,
                feature_vector=json.dumps([]),
                address="浙江省杭州市之江路148号",
                description="大型宋文化主题公园",
            ),
            POI(
                name="河坊街",
                longitude=120.1680,
                latitude=30.2390,
                type_tags=json.dumps(["景区", "历史文化", "购物", "美食"]),
                rating=4.2,
                open_hours="全天",
                max_capacity=30000,
                feature_vector=json.dumps([]),
                address="浙江省杭州市上城区河坊街",
                description="杭州历史文化街区，特色小吃聚集地",
            ),
            POI(
                name="胡庆余堂",
                longitude=120.1660,
                latitude=30.2380,
                type_tags=json.dumps(["景区", "历史文化"]),
                rating=4.3,
                open_hours="08:00-17:00",
                max_capacity=500,
                feature_vector=json.dumps([]),
                address="浙江省杭州市上城区大井巷95号",
                description="百年中药老字号，国家重点文物保护单位",
            ),
            POI(
                name="西溪湿地",
                longitude=120.0780,
                latitude=30.2620,
                type_tags=json.dumps(["景区", "自然风光"]),
                rating=4.5,
                open_hours="08:00-17:30",
                max_capacity=15000,
                feature_vector=json.dumps([]),
                address="浙江省杭州市西湖区天目山路518号",
                description="国家湿地公园，生态旅游胜地",
            ),
            POI(
                name="外婆家（西湖店）",
                longitude=120.1320,
                latitude=30.2490,
                type_tags=json.dumps(["美食", "餐厅"]),
                rating=4.4,
                open_hours="11:00-21:30",
                max_capacity=400,
                feature_vector=json.dumps([]),
                address="浙江省杭州市西湖区龙井路1号",
                description="杭帮菜连锁品牌，人气极高",
            ),
            POI(
                name="断桥残雪",
                longitude=120.1490,
                latitude=30.2590,
                type_tags=json.dumps(["景区", "自然风光"]),
                rating=4.7,
                open_hours="全天",
                max_capacity=20000,
                feature_vector=json.dumps([]),
                address="浙江省杭州市西湖区白堤东端",
                description="西湖十景之一，白娘子传说发源地",
            ),
        ]

        db.add_all(sample_pois)
        db.commit()
        print(f"已插入 {len(sample_pois)} 条示例景点数据。")
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    seed_sample_pois()
