"""
Repository interfaces (abstract base classes)
"""
from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from ..entities import Dispute, User


class DisputeRepository(ABC):
    """Abstract repository for Dispute aggregate"""
    
    @abstractmethod
    async def save(self, dispute: Dispute) -> None:
        """Save dispute"""
        pass
    
    @abstractmethod
    async def find_by_id(self, dispute_id: UUID) -> Optional[Dispute]:
        """Find dispute by ID"""
        pass
    
    @abstractmethod
    async def find_by_stripe_id(self, stripe_dispute_id: str) -> Optional[Dispute]:
        """Find dispute by Stripe dispute ID"""
        pass
    
    @abstractmethod
    async def find_by_user(self, user_id: UUID, limit: int = 100, offset: int = 0) -> List[Dispute]:
        """Find all disputes for a user"""
        pass
    
    @abstractmethod
    async def find_actionable(self, user_id: UUID) -> List[Dispute]:
        """Find disputes that can still be acted upon"""
        pass


class UserRepository(ABC):
    """Abstract repository for User"""
    
    @abstractmethod
    async def save(self, user: User) -> None:
        """Save user"""
        pass
    
    @abstractmethod
    async def find_by_id(self, user_id: UUID) -> Optional[User]:
        """Find user by ID"""
        pass
    
    @abstractmethod
    async def find_by_email(self, email: str) -> Optional[User]:
        """Find user by email"""
        pass
