"""
SQLAlchemy database models (ORM layer)
"""
from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, JSON, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from ...domain.entities import DisputeReason, DisputeStatus, DecisionType

Base = declarative_base()


class UserModel(Base):
    """User ORM model"""
    __tablename__ = "users"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    stripe_account_id = Column(String(255), nullable=True)
    stripe_access_token = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    disputes = relationship("DisputeModel", back_populates="user", cascade="all, delete-orphan")


class DisputeModel(Base):
    """Dispute ORM model"""
    __tablename__ = "disputes"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    stripe_dispute_id = Column(String(255), unique=True, nullable=False, index=True)
    stripe_charge_id = Column(String(255), nullable=False, index=True)
    
    # Amount
    amount_cents = Column(Integer, nullable=False)
    currency = Column(String(3), default="usd", nullable=False)
    
    # Status
    reason = Column(SQLEnum(DisputeReason), nullable=False)
    status = Column(SQLEnum(DisputeStatus), default=DisputeStatus.RECEIVED, nullable=False, index=True)
    
    # Dates
    deadline = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # JSON fields
    metadata = Column(JSON, default=dict)
    evidence = Column(JSON, nullable=True)
    decision_data = Column(JSON, nullable=True)
    submission_data = Column(JSON, nullable=True)
    outcome_data = Column(JSON, nullable=True)
    
    # Relationships
    user = relationship("UserModel", back_populates="disputes")
