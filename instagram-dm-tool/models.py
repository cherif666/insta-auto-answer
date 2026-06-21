from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.sql import func
from database import Base


class Config(Base):
    __tablename__ = "config"

    id = Column(Integer, primary_key=True, default=1)
    access_token = Column(String, nullable=True)
    page_id = Column(String, nullable=True)
    instagram_account_id = Column(String, nullable=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, autoincrement=True)
    post_id = Column(String, nullable=False)
    post_caption = Column(Text, nullable=True)
    post_thumbnail = Column(String, nullable=True)
    keywords = Column(String, nullable=False)  # comma-separated
    comment_reply = Column(Text, nullable=False)
    dm_message = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())


class ProcessedComment(Base):
    __tablename__ = "processed_comments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    comment_id = Column(String, unique=True, nullable=False)
    campaign_id = Column(Integer, nullable=False)
    processed_at = Column(DateTime, server_default=func.now())
