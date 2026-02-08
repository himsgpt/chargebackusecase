"""
Domain entities - core business objects
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from uuid import UUID, uuid4
from decimal import Decimal


class DisputeReason(str, Enum):
    """Stripe dispute reason codes"""
    FRAUDULENT = "fraudulent"
    PRODUCT_NOT_RECEIVED = "product_not_received"
    PRODUCT_UNACCEPTABLE = "product_unacceptable"
    DUPLICATE = "duplicate"
    SUBSCRIPTION_CANCELED = "subscription_canceled"
    CREDIT_NOT_PROCESSED = "credit_not_processed"
    GENERAL = "general"
    OTHER = "other"


class DisputeStatus(str, Enum):
    """Dispute processing status"""
    RECEIVED = "received"  # Just received from Stripe
    PROCESSING = "processing"  # Agent is working on it
    NEEDS_RESPONSE = "needs_response"  # Ready to submit
    SUBMITTED = "submitted"  # Evidence submitted to Stripe
    UNDER_REVIEW = "under_review"  # Stripe is reviewing
    WON = "won"  # We won!
    LOST = "lost"  # We lost
    ACCEPTED = "accepted"  # We decided not to fight


class DecisionType(str, Enum):
    """Agent decision on dispute"""
    FIGHT = "fight"  # Fight this dispute
    ACCEPT = "accept"  # Accept the chargeback


@dataclass
class Money:
    """Value object for money"""
    amount_cents: int  # Store as cents to avoid float issues
    currency: str = "usd"
    
    @property
    def amount_dollars(self) -> Decimal:
        return Decimal(self.amount_cents) / 100
    
    @classmethod
    def from_dollars(cls, amount: float, currency: str = "usd") -> "Money":
        return cls(amount_cents=int(amount * 100), currency=currency)
    
    def __str__(self) -> str:
        return f"${self.amount_dollars:.2f} {self.currency.upper()}"


@dataclass
class Evidence:
    """Evidence for disputing a chargeback"""
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    product_description: Optional[str] = None
    customer_communication: Optional[str] = None
    shipping_tracking_number: Optional[str] = None
    shipping_carrier: Optional[str] = None
    shipping_date: Optional[str] = None
    refund_policy: Optional[str] = None
    refund_policy_disclosure: Optional[str] = None
    cancellation_policy: Optional[str] = None
    cancellation_policy_disclosure: Optional[str] = None
    customer_signature: Optional[str] = None
    receipt: Optional[str] = None
    service_date: Optional[str] = None
    service_documentation: Optional[str] = None
    additional_info: Dict[str, Any] = field(default_factory=dict)
    
    def to_stripe_format(self) -> Dict[str, str]:
        """Convert to Stripe API format"""
        evidence_dict = {}
        
        if self.customer_name:
            evidence_dict["customer_name"] = self.customer_name
        if self.customer_email:
            evidence_dict["customer_email_address"] = self.customer_email
        if self.product_description:
            evidence_dict["product_description"] = self.product_description
        if self.customer_communication:
            evidence_dict["customer_communication"] = self.customer_communication
        if self.shipping_tracking_number:
            evidence_dict["shipping_tracking_number"] = self.shipping_tracking_number
        if self.shipping_carrier:
            evidence_dict["shipping_carrier"] = self.shipping_carrier
        if self.shipping_date:
            evidence_dict["shipping_date"] = self.shipping_date
        if self.refund_policy:
            evidence_dict["refund_policy"] = self.refund_policy
        if self.cancellation_policy:
            evidence_dict["cancellation_policy"] = self.cancellation_policy
        if self.service_date:
            evidence_dict["service_date"] = self.service_date
        
        return evidence_dict


@dataclass
class Decision:
    """Agent's decision on whether to fight the dispute"""
    decision: DecisionType
    confidence: float  # 0.0 - 1.0
    reasoning: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def is_confident(self) -> bool:
        """Check if confidence is high enough"""
        return self.confidence >= 0.7
    
    def should_fight(self) -> bool:
        """Check if we should fight this dispute"""
        return self.decision == DecisionType.FIGHT


@dataclass
class Submission:
    """Record of evidence submission to Stripe"""
    id: UUID = field(default_factory=uuid4)
    submitted_at: datetime = field(default_factory=datetime.utcnow)
    stripe_response: Dict[str, Any] = field(default_factory=dict)
    success: bool = True
    error_message: Optional[str] = None


@dataclass
class Outcome:
    """Final outcome of the dispute"""
    result: str  # 'won' or 'lost'
    resolved_at: datetime
    details: Optional[str] = None


@dataclass
class Dispute:
    """
    Aggregate Root - main entity for dispute handling
    """
    id: UUID
    user_id: UUID
    stripe_dispute_id: str
    stripe_charge_id: str
    amount: Money
    reason: DisputeReason
    status: DisputeStatus
    deadline: datetime
    created_at: datetime
    updated_at: datetime
    
    # Related entities
    evidence: Optional[Evidence] = None
    decision: Optional[Decision] = None
    submission: Optional[Submission] = None
    outcome: Optional[Outcome] = None
    
    # Metadata from Stripe
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def is_actionable(self) -> bool:
        """Can we still submit evidence?"""
        return (
            self.status in [DisputeStatus.RECEIVED, DisputeStatus.PROCESSING, DisputeStatus.NEEDS_RESPONSE]
            and self.deadline > datetime.utcnow()
        )
    
    def should_fight(self) -> bool:
        """Should we fight this dispute based on decision?"""
        if not self.decision:
            return False
        return self.decision.should_fight() and self.decision.is_confident()
    
    def apply_decision(self, decision: Decision) -> None:
        """Apply agent decision"""
        self.decision = decision
        if decision.decision == DecisionType.ACCEPT:
            self.status = DisputeStatus.ACCEPTED
        else:
            self.status = DisputeStatus.NEEDS_RESPONSE
        self.updated_at = datetime.utcnow()
    
    def attach_evidence(self, evidence: Evidence) -> None:
        """Attach evidence"""
        self.evidence = evidence
        self.updated_at = datetime.utcnow()
    
    def mark_submitted(self, submission: Submission) -> None:
        """Mark as submitted"""
        self.submission = submission
        self.status = DisputeStatus.SUBMITTED
        self.updated_at = datetime.utcnow()
    
    def update_outcome(self, outcome: Outcome) -> None:
        """Update with final outcome"""
        self.outcome = outcome
        self.status = DisputeStatus.WON if outcome.result == "won" else DisputeStatus.LOST
        self.updated_at = datetime.utcnow()
    
    @classmethod
    def from_stripe(cls, stripe_dispute: Dict[str, Any], user_id: UUID) -> "Dispute":
        """Create from Stripe dispute object"""
        return cls(
            id=uuid4(),
            user_id=user_id,
            stripe_dispute_id=stripe_dispute["id"],
            stripe_charge_id=stripe_dispute["charge"],
            amount=Money(amount_cents=stripe_dispute["amount"], currency=stripe_dispute["currency"]),
            reason=DisputeReason(stripe_dispute.get("reason", "other")),
            status=DisputeStatus.RECEIVED,
            deadline=datetime.fromtimestamp(stripe_dispute["evidence_details"]["due_by"]),
            created_at=datetime.fromtimestamp(stripe_dispute["created"]),
            updated_at=datetime.utcnow(),
            metadata=stripe_dispute.get("metadata", {}),
        )
