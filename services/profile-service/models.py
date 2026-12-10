from sqlalchemy import Column, Integer, String
from database import Base


class UserProfile(Base):
    __tablename__ = "unideal_profiles"

    user_id = Column(String(100), primary_key=True)
    display_name = Column(String(150), nullable=True)
    location = Column(String(100), nullable=False, default="")


class Favorite(Base):
    __tablename__ = "unideal_favorites"

    user_id = Column(String(100), primary_key=True)
    listing_id = Column(Integer, primary_key=True)
