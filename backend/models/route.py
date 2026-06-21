from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.db.database import Base


class RouteRecord(Base):
    """保存用户生成的路线记录"""
    __tablename__ = "route_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    route_type = Column(String(20), nullable=False)   # food / scenic / composite
    poi_sequence = Column(Text, default="[]")          # JSON 字符串，有序景点 ID 列表
    total_distance = Column(Float, default=0.0)        # 总距离（km）
    estimated_duration = Column(Float, default=0.0)    # 预计游览时长（小时）
    estimated_cost = Column(Float, default=0.0)        # 费用估算（元）
    node_scores = Column(Text, default="[]")           # JSON 字符串，各节点权重得分
    created_at = Column(DateTime, server_default=func.now())
