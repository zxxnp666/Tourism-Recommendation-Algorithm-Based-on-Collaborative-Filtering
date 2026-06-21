from sqlalchemy import Column, Integer, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.db.database import Base


class CrowdingHistory(Base):
    """景点历史人数记录，用于计算历史均值（降级兜底）"""
    __tablename__ = "crowding_history"

    id = Column(Integer, primary_key=True, index=True)
    poi_id = Column(Integer, ForeignKey("pois.id"), nullable=False, index=True)
    current_count = Column(Integer, default=0)
    crowding_index = Column(Float, default=0.0)   # current_count / max_capacity
    is_estimated = Column(Boolean, default=False)  # True 表示使用历史均值估算
    recorded_at = Column(DateTime, server_default=func.now())

    poi = relationship("POI", back_populates="crowding_history")
