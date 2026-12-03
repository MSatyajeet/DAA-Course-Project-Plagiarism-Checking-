"""SQLAlchemy Data Models for Users, Comparison History, and Password Reset Tokens."""

import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float
from sqlalchemy.orm import relationship
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    comparisons = relationship("ComparisonRecord", back_populates="user", cascade="all, delete-orphan")
    reset_tokens = relationship("PasswordResetToken", back_populates="user", cascade="all, delete-orphan")


class ComparisonRecord(Base):
    __tablename__ = "comparison_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    tool_type = Column(String(50), nullable=False)  # similarity-check, plagiarism-check, etc.
    title = Column(String(255), nullable=True)
    
    # Excerpts stored by default (safe)
    doc1_excerpt = Column(String(500), nullable=True)
    doc2_excerpt = Column(String(500), nullable=True)
    
    # Metric summary
    similarity_score = Column(Float, nullable=True)
    algorithm_metrics_json = Column(Text, nullable=True)
    
    # Optional full text storage (only when save_content is explicitly True)
    save_content = Column(Boolean, default=False)
    doc1_full_text = Column(Text, nullable=True)
    doc2_full_text = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    # Relationship
    user = relationship("User", back_populates="comparisons")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash = Column(String(255), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="reset_tokens")
