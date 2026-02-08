"""
PostgreSQL implementation of repositories
"""
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...domain.repositories import DisputeRepository, UserRepository
from ...domain.entities import Dispute, User, Money, Evidence, Decision, Submission, Outcome, DecisionType
from .models import DisputeModel, UserModel


class PostgresDisputeRepository(DisputeRepository):
    """PostgreSQL implementation of DisputeRepository"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def save(self, dispute: Dispute) -> None:
        """Save dispute"""
        # Find existing or create new
        result = await self.session.execute(
            select(DisputeModel).where(DisputeModel.id == dispute.id)
        )
        model = result.scalar_one_or_none()
        
        if model:
            # Update existing
            self._update_model_from_entity(model, dispute)
        else:
            # Create new
            model = self._entity_to_model(dispute)
            self.session.add(model)
        
        await self.session.flush()
    
    async def find_by_id(self, dispute_id: UUID) -> Optional[Dispute]:
        """Find dispute by ID"""
        result = await self.session.execute(
            select(DisputeModel).where(DisputeModel.id == dispute_id)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def find_by_stripe_id(self, stripe_dispute_id: str) -> Optional[Dispute]:
        """Find dispute by Stripe dispute ID"""
        result = await self.session.execute(
            select(DisputeModel).where(DisputeModel.stripe_dispute_id == stripe_dispute_id)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def find_by_user(self, user_id: UUID, limit: int = 100, offset: int = 0) -> List[Dispute]:
        """Find all disputes for a user"""
        result = await self.session.execute(
            select(DisputeModel)
            .where(DisputeModel.user_id == user_id)
            .order_by(DisputeModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        models = result.scalars().all()
        return [self._model_to_entity(m) for m in models]
    
    async def find_actionable(self, user_id: UUID) -> List[Dispute]:
        """Find disputes that can still be acted upon"""
        result = await self.session.execute(
            select(DisputeModel)
            .where(
                DisputeModel.user_id == user_id,
                DisputeModel.deadline > datetime.utcnow(),
                DisputeModel.status.in_(['received', 'processing', 'needs_response'])
            )
            .order_by(DisputeModel.deadline.asc())
        )
        models = result.scalars().all()
        return [self._model_to_entity(m) for m in models]
    
    def _entity_to_model(self, dispute: Dispute) -> DisputeModel:
        """Convert entity to ORM model"""
        return DisputeModel(
            id=dispute.id,
            user_id=dispute.user_id,
            stripe_dispute_id=dispute.stripe_dispute_id,
            stripe_charge_id=dispute.stripe_charge_id,
            amount_cents=dispute.amount.amount_cents,
            currency=dispute.amount.currency,
            reason=dispute.reason,
            status=dispute.status,
            deadline=dispute.deadline,
            created_at=dispute.created_at,
            updated_at=dispute.updated_at,
            metadata=dispute.metadata,
            evidence=dispute.evidence.__dict__ if dispute.evidence else None,
            decision_data=self._decision_to_dict(dispute.decision) if dispute.decision else None,
            submission_data=dispute.submission.__dict__ if dispute.submission else None,
            outcome_data=dispute.outcome.__dict__ if dispute.outcome else None,
        )
    
    def _update_model_from_entity(self, model: DisputeModel, dispute: Dispute) -> None:
        """Update model from entity"""
        model.status = dispute.status
        model.updated_at = dispute.updated_at
        model.metadata = dispute.metadata
        model.evidence = dispute.evidence.__dict__ if dispute.evidence else None
        model.decision_data = self._decision_to_dict(dispute.decision) if dispute.decision else None
        model.submission_data=dispute.submission.__dict__ if dispute.submission else None
        model.outcome_data = dispute.outcome.__dict__ if dispute.outcome else None
    
    def _model_to_entity(self, model: DisputeModel) -> Dispute:
        """Convert ORM model to entity"""
        return Dispute(
            id=model.id,
            user_id=model.user_id,
            stripe_dispute_id=model.stripe_dispute_id,
            stripe_charge_id=model.stripe_charge_id,
            amount=Money(amount_cents=model.amount_cents, currency=model.currency),
            reason=model.reason,
            status=model.status,
            deadline=model.deadline,
            created_at=model.created_at,
            updated_at=model.updated_at,
            metadata=model.metadata or {},
            evidence=Evidence(**model.evidence) if model.evidence else None,
            decision=self._dict_to_decision(model.decision_data) if model.decision_data else None,
            submission=Submission(**model.submission_data) if model.submission_data else None,
            outcome=Outcome(**model.outcome_data) if model.outcome_data else None,
        )
    
    def _decision_to_dict(self, decision: Decision) -> dict:
        """Convert decision to dict"""
        return {
            "decision": decision.decision.value,
            "confidence": decision.confidence,
            "reasoning": decision.reasoning,
            "created_at": decision.created_at.isoformat(),
        }
    
    def _dict_to_decision(self, data: dict) -> Decision:
        """Convert dict to decision"""
        return Decision(
            decision=DecisionType(data["decision"]),
            confidence=data["confidence"],
            reasoning=data["reasoning"],
            created_at=datetime.fromisoformat(data["created_at"]),
        )


class PostgresUserRepository(UserRepository):
    """PostgreSQL implementation of UserRepository"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def save(self, user: User) -> None:
        """Save user"""
        result = await self.session.execute(
            select(UserModel).where(UserModel.id == user.id)
        )
        model = result.scalar_one_or_none()
        
        if model:
            # Update existing
            model.email = user.email
            model.password_hash = user.password_hash
            model.stripe_account_id = user.stripe_account_id
            model.stripe_access_token = user.stripe_access_token
            model.is_active = user.is_active
            model.updated_at = user.updated_at
        else:
            # Create new
            model = UserModel(
                id=user.id,
                email=user.email,
                password_hash=user.password_hash,
                stripe_account_id=user.stripe_account_id,
                stripe_access_token=user.stripe_access_token,
                is_active=user.is_active,
                created_at=user.created_at,
                updated_at=user.updated_at,
            )
            self.session.add(model)
        
        await self.session.flush()
    
    async def find_by_id(self, user_id: UUID) -> Optional[User]:
        """Find user by ID"""
        result = await self.session.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def find_by_email(self, email: str) -> Optional[User]:
        """Find user by email"""
        result = await self.session.execute(
            select(UserModel).where(UserModel.email == email)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    def _model_to_entity(self, model: UserModel) -> User:
        """Convert model to entity"""
        return User(
            id=model.id,
            email=model.email,
            password_hash=model.password_hash,
            stripe_account_id=model.stripe_account_id,
            stripe_access_token=model.stripe_access_token,
            created_at=model.created_at,
            updated_at=model.updated_at,
            is_active=model.is_active,
        )
