from sqlalchemy import Column, Integer, String, Text, Enum, ForeignKey, TIMESTAMP, TINYINT
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from database import Base


class Role(str, enum.Enum):
    user = "user"
    admin = "admin"


class DecisionResult(str, enum.Enum):
    do = "do"
    dont = "dont"


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(Role), nullable=False, default=Role.user, index=True)
    token_version = Column(Integer, default=1)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 관계 설정
    decisions = relationship("Decision", back_populates="user", cascade="all, delete-orphan")


class Decision(Base):
    __tablename__ = "decisions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    context = Column(Text)
    result = Column(Enum(DecisionResult), nullable=False, index=True)
    quote = Column(String(255))
    regret_level = Column(TINYINT)  # 0-10
    mood_before = Column(TINYINT)   # -5 ~ +5
    mood_after = Column(TINYINT)    # -5 ~ +5
    spin_count = Column(Integer, default=1)
    decided_at = Column(TIMESTAMP, server_default=func.now(), index=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    # 관계 설정
    user = relationship("User", back_populates="decisions")


