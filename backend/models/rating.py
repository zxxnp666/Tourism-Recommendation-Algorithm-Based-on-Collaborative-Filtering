from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.db.database import Base


class Rating(Base):
    __tablename__ = "ratings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    poi_id = Column(Integer, ForeignKey("pois.id"), nullable=False)
    score = Column(Float, nullable=False)   # 1.0 - 5.0
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("user_id", "poi_id", name="uq_user_poi_rating"),
    )

    user = relationship("User", back_populates="ratings")
    poi = relationship("POI", back_populates="ratings")
