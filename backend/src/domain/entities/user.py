"""
User entity
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4


@dataclass
class User:
    """User (merchant) who connects their Stripe account"""
    id: UUID
    email: str
    password_hash: str
    stripe_account_id: Optional[str] = None
    stripe_access_token: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    is_active: bool = True
    
    def has_stripe_connected(self) -> bool:
        """Check if user has connected Stripe"""
        return bool(self.stripe_account_id and self.stripe_access_token)
    
    @classmethod
    def create(cls, email: str, password_hash: str) -> "User":
        """Factory method to create new user"""
        return cls(
            id=uuid4(),
            email=email,
            password_hash=password_hash,
        )
