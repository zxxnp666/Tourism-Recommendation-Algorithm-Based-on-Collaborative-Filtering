from sqlalchemy import Column, Integer, String, Float, Text, Boolean
from sqlalchemy.orm import relationship
from backend.db.database import Base


class POI(Base):
    __tablename__ = "pois"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    longitude = Column(Float, nullable=False)
    latitude = Column(Float, nullable=False)
    type_tags = Column(Text, default="[]")
    rating = Column(Float, default=3.0)
    open_hours = Column(String(100), default="全天")
    max_capacity = Column(Integer, default=1000)
    feature_vector = Column(Text, default="[]")
    address = Column(String(200), default="")
    description = Column(Text, default="")
    needs_review = Column(Boolean, default=False)

    ratings = relationship("Rating", back_populates="poi", cascade="all, delete-orphan")
    favorites = relationship("Favorite", back_populates="poi", cascade="all, delete-orphan")
    crowding_history = relationship("CrowdingHistory", back_populates="poi", cascade="all, delete-orphan", lazy="dynamic")
