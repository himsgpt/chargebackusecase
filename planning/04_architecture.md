# Technical Architecture - Chargeback MVP

## Architecture Principles

1. **Domain-Driven Design** - Clear bounded contexts
2. **Simplicity First** - No premature optimization
3. **Local-First Development** - Docker everything
4. **Easy Migration** - From local → cloud seamlessly
5. **Observability Built-In** - Logging and tracing from day 1

---

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        EXTERNAL SYSTEMS                      │
├─────────────────────────────────────────────────────────────┤
│  Stripe API          │  Stripe Webhooks  │  LLM API         │
│  (disputes, charges) │  (events)         │  (GPT/Ollama)    │
└──────────┬───────────┴─────────┬─────────┴────────┬─────────┘
           │                     │                   │
           │                     ▼                   │
           │            ┌─────────────────┐          │
           │            │  Webhook Handler │          │
           │            │   (FastAPI)      │          │
           │            └────────┬─────────┘          │
           │                     │                    │
           │                     ▼                    │
           │            ┌─────────────────┐          │
           │            │   Task Queue     │          │
           │            │   (Redis)        │          │
           │            └────────┬─────────┘          │
           │                     │                    │
           │                     ▼                    │
           │            ┌─────────────────┐          │
           └───────────►│  Agent Worker   │◄─────────┘
                        │  (LangGraph)    │
                        └────────┬─────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │   Domain Layer   │
                        │  (Business Logic)│
                        └────────┬─────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │   PostgreSQL     │
                        │   (Persistence)  │
                        └──────────────────┘
                                 ▲
                                 │
                        ┌────────┴─────────┐
                        │   API Server     │
                        │   (FastAPI)      │
                        └────────┬─────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │  React Dashboard │
                        │  (Frontend)      │
                        └──────────────────┘
```

---

## Layer Architecture (Domain-Driven Design)

### 1. Domain Layer (Core Business Logic)

**Purpose**: Pure business logic, no infrastructure dependencies

#### Entities

**Dispute** (Aggregate Root)
```python
@dataclass
class Dispute:
    id: UUID
    stripe_dispute_id: str
    stripe_charge_id: str
    amount: Money
    reason: DisputeReason
    status: DisputeStatus
    deadline: datetime
    created_at: datetime
    
    # Relationships
    evidence: Optional[Evidence]
    decision: Optional[Decision]
    submission: Optional[Submission]
    outcome: Optional[Outcome]
    
    def is_actionable(self) -> bool:
        """Can we still submit evidence?"""
        return self.status == DisputeStatus.NEEDS_RESPONSE and \
               self.deadline > datetime.now()
    
    def should_fight(self, decision: Decision) -> bool:
        """Should we fight this dispute?"""
        return decision.decision == DecisionType.FIGHT and \
               decision.confidence > 0.6
```

**Evidence** (Value Object)
```python
@dataclass
class Evidence:
    customer_name: str
    product_description: str
    customer_communication: Optional[str]
    shipping_tracking_number: Optional[str]
    refund_policy: Optional[str]
    additional_info: Dict[str, Any]
    
    def to_stripe_format(self) -> Dict[str, str]:
        """Convert to Stripe API format"""
        return {
            "customer_name": self.customer_name,
            "product_description": self.product_description,
            # ... map all fields
        }
```

**Decision** (Value Object)
```python
@dataclass
class Decision:
    decision: DecisionType  # FIGHT or ACCEPT
    confidence: float  # 0.0 - 1.0
    reasoning: str
    created_at: datetime
    
    def is_confident(self) -> bool:
        return self.confidence >= 0.7
```

#### Enums
```python
class DisputeReason(Enum):
    FRAUDULENT = "fraudulent"
    PRODUCT_NOT_RECEIVED = "product_not_received"
    PRODUCT_UNACCEPTABLE = "product_unacceptable"
    DUPLICATE = "duplicate"
    SUBSCRIPTION_CANCELED = "subscription_canceled"
    OTHER = "other"

class DisputeStatus(Enum):
    NEEDS_RESPONSE = "needs_response"
    UNDER_REVIEW = "under_review"
    WON = "won"
    LOST = "lost"
    ACCEPTED = "accepted"

class DecisionType(Enum):
    FIGHT = "fight"
    ACCEPT = "accept"
```

#### Domain Services
```python
class DisputeDecisionService:
    """Makes fight/accept decisions"""
    
    def should_fight(self, dispute: Dispute, evidence: Evidence) -> Decision:
        # Business rules for decision-making
        if evidence.has_strong_proof():
            return Decision(DecisionType.FIGHT, 0.9, "Strong evidence")
        elif dispute.amount < Money(10, "USD"):
            return Decision(DecisionType.ACCEPT, 0.8, "Amount too small")
        # ... more rules
```

---

### 2. Application Layer (Use Cases)

**Purpose**: Orchestrate domain logic, coordinate between layers

#### Use Cases (Commands)

**ProcessDisputeUseCase**
```python
class ProcessDisputeUseCase:
    def __init__(
        self,
        dispute_repo: DisputeRepository,
        stripe_client: StripeClient,
        agent_orchestrator: AgentOrchestrator,
        event_bus: EventBus
    ):
        self.dispute_repo = dispute_repo
        self.stripe_client = stripe_client
        self.agent_orchestrator = agent_orchestrator
        self.event_bus = event_bus
    
    async def execute(self, stripe_dispute_id: str) -> ProcessDisputeResult:
        # 1. Fetch dispute from Stripe
        stripe_dispute = await self.stripe_client.get_dispute(stripe_dispute_id)
        
        # 2. Create domain entity
        dispute = Dispute.from_stripe(stripe_dispute)
        
        # 3. Save to DB
        await self.dispute_repo.save(dispute)
        
        # 4. Trigger agent workflow
        result = await self.agent_orchestrator.process(dispute)
        
        # 5. Update dispute with results
        dispute.apply_decision(result.decision)
        dispute.attach_evidence(result.evidence)
        
        # 6. Submit if decision is FIGHT
        if dispute.should_fight(result.decision):
            submission = await self.stripe_client.submit_evidence(
                dispute.stripe_dispute_id,
                result.evidence.to_stripe_format()
            )
            dispute.mark_submitted(submission)
        
        # 7. Save final state
        await self.dispute_repo.save(dispute)
        
        # 8. Publish event
        await self.event_bus.publish(DisputeProcessedEvent(dispute))
        
        return ProcessDisputeResult(dispute=dispute, success=True)
```

**GetDisputeMetricsUseCase**
```python
class GetDisputeMetricsUseCase:
    def __init__(self, dispute_repo: DisputeRepository):
        self.dispute_repo = dispute_repo
    
    async def execute(self, user_id: UUID, period: Period) -> DisputeMetrics:
        disputes = await self.dispute_repo.find_by_user_and_period(user_id, period)
        
        return DisputeMetrics(
            total_disputes=len(disputes),
            won=len([d for d in disputes if d.status == DisputeStatus.WON]),
            lost=len([d for d in disputes if d.status == DisputeStatus.LOST]),
            pending=len([d for d in disputes if d.is_pending()]),
            total_recovered=sum(d.amount for d in disputes if d.status == DisputeStatus.WON),
            win_rate=calculate_win_rate(disputes)
        )
```

---

### 3. Infrastructure Layer

**Purpose**: Technical implementations (DB, APIs, external services)

#### Repositories (Data Access)
```python
class PostgresDisputeRepository(DisputeRepository):
    """Postgres implementation of dispute repository"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def save(self, dispute: Dispute) -> None:
        # Map domain entity to ORM model
        model = DisputeModel.from_entity(dispute)
        self.db.add(model)
        await self.db.commit()
    
    async def find_by_id(self, dispute_id: UUID) -> Optional[Dispute]:
        result = await self.db.execute(
            select(DisputeModel).where(DisputeModel.id == dispute_id)
        )
        model = result.scalar_one_or_none()
        return model.to_entity() if model else None
```

#### External Service Adapters

**StripeClient**
```python
class StripeClient:
    """Adapter for Stripe API"""
    
    def __init__(self, api_key: str):
        stripe.api_key = api_key
    
    async def get_dispute(self, dispute_id: str) -> StripeDispute:
        return await stripe.Dispute.retrieve_async(dispute_id)
    
    async def submit_evidence(
        self, 
        dispute_id: str, 
        evidence: Dict[str, str]
    ) -> StripeSubmission:
        return await stripe.Dispute.modify_async(
            dispute_id,
            evidence=evidence
        )
```

**LLMClient**
```python
class LLMClient(ABC):
    @abstractmethod
    async def complete(self, prompt: str, model: str) -> str:
        pass

class OpenAIClient(LLMClient):
    async def complete(self, prompt: str, model: str = "gpt-4o-mini") -> str:
        response = await openai.ChatCompletion.acreate(
            model=model,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content

class OllamaClient(LLMClient):
    async def complete(self, prompt: str, model: str = "llama3.1:8b") -> str:
        # Call local Ollama API
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:11434/api/generate",
                json={"model": model, "prompt": prompt}
            )
            return response.json()["response"]
```

---

### 4. Agent Layer (AI Orchestration)

**Purpose**: LangGraph-based agent workflow

#### Agent Orchestrator
```python
class AgentOrchestrator:
    """Main agent workflow using LangGraph"""
    
    def __init__(
        self,
        llm_client: LLMClient,
        stripe_client: StripeClient
    ):
        self.llm = llm_client
        self.stripe = stripe_client
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        workflow = StateGraph(DisputeState)
        
        # Add nodes
        workflow.add_node("classify", self._classify_dispute)
        workflow.add_node("gather_evidence", self._gather_evidence)
        workflow.add_node("make_decision", self._make_decision)
        workflow.add_node("build_evidence", self._build_evidence)
        
        # Add edges
        workflow.add_edge(START, "classify")
        workflow.add_edge("classify", "gather_evidence")
        workflow.add_edge("gather_evidence", "make_decision")
        workflow.add_conditional_edges(
            "make_decision",
            self._should_fight,
            {
                True: "build_evidence",
                False: END
            }
        )
        workflow.add_edge("build_evidence", END)
        
        return workflow.compile()
    
    async def process(self, dispute: Dispute) -> AgentResult:
        initial_state = DisputeState(dispute=dispute)
        final_state = await self.graph.ainvoke(initial_state)
        
        return AgentResult(
            decision=final_state["decision"],
            evidence=final_state["evidence"],
            metadata=final_state["metadata"]
        )
    
    async def _classify_dispute(self, state: DisputeState) -> DisputeState:
        prompt = f"""
        Classify this dispute:
        Reason: {state.dispute.reason}
        Amount: {state.dispute.amount}
        
        Output JSON with: type, key_facts, complexity
        """
        response = await self.llm.complete(prompt)
        classification = json.loads(response)
        
        state["classification"] = classification
        return state
    
    async def _gather_evidence(self, state: DisputeState) -> DisputeState:
        # Fetch data from Stripe
        charge = await self.stripe.get_charge(state.dispute.stripe_charge_id)
        customer = await self.stripe.get_customer(charge.customer)
        
        state["raw_evidence"] = {
            "charge": charge,
            "customer": customer,
            "metadata": charge.metadata
        }
        return state
    
    async def _make_decision(self, state: DisputeState) -> DisputeState:
        prompt = f"""
        Decide if we should fight this dispute.
        
        Evidence: {state["raw_evidence"]}
        Classification: {state["classification"]}
        
        Output JSON with: decision (fight/accept), confidence, reasoning
        """
        response = await self.llm.complete(prompt)
        decision_data = json.loads(response)
        
        state["decision"] = Decision(
            decision=DecisionType(decision_data["decision"]),
            confidence=decision_data["confidence"],
            reasoning=decision_data["reasoning"],
            created_at=datetime.now()
        )
        return state
    
    async def _build_evidence(self, state: DisputeState) -> DisputeState:
        prompt = f"""
        Build compelling evidence for Stripe.
        
        Dispute: {state.dispute.reason}
        Data: {state["raw_evidence"]}
        
        Output JSON with Stripe evidence fields.
        """
        response = await self.llm.complete(prompt)
        evidence_data = json.loads(response)
        
        state["evidence"] = Evidence(**evidence_data)
        return state
    
    def _should_fight(self, state: DisputeState) -> bool:
        return state["decision"].decision == DecisionType.FIGHT
```

---

### 5. API Layer (FastAPI)

**Purpose**: HTTP endpoints for frontend and webhooks

#### Main Application
```python
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Chargeback MVP API")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency injection
def get_db() -> AsyncSession:
    # Return DB session
    pass

def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    # Verify JWT token
    pass

# Webhook endpoint
@app.post("/webhooks/stripe")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(400, "Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(400, "Invalid signature")
    
    if event.type == "charge.dispute.created":
        dispute_id = event.data.object.id
        
        # Queue for processing
        await task_queue.enqueue(
            "process_dispute",
            dispute_id=dispute_id
        )
    
    return {"status": "received"}

# API endpoints
@app.get("/api/disputes")
async def list_disputes(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    use_case = GetDisputesUseCase(dispute_repo=DisputeRepository(db))
    disputes = await use_case.execute(user.id)
    return {"disputes": [d.to_dict() for d in disputes]}

@app.get("/api/disputes/{dispute_id}")
async def get_dispute(
    dispute_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    use_case = GetDisputeUseCase(dispute_repo=DisputeRepository(db))
    dispute = await use_case.execute(dispute_id, user.id)
    
    if not dispute:
        raise HTTPException(404, "Dispute not found")
    
    return {"dispute": dispute.to_dict()}

@app.get("/api/metrics")
async def get_metrics(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    use_case = GetDisputeMetricsUseCase(dispute_repo=DisputeRepository(db))
    metrics = await use_case.execute(user.id, Period.THIS_MONTH)
    return {"metrics": metrics.to_dict()}
```

---

### 6. Frontend Layer (React)

**Purpose**: User interface

#### Structure
```
frontend/
├── src/
│   ├── pages/
│   │   ├── Dashboard.tsx       # Metrics overview
│   │   ├── DisputeList.tsx     # List of disputes
│   │   ├── DisputeDetail.tsx   # Single dispute view
│   │   ├── Login.tsx           # Authentication
│   │   └── Settings.tsx        # Stripe connection
│   ├── components/
│   │   ├── DisputeCard.tsx
│   │   ├── MetricsWidget.tsx
│   │   └── StatusBadge.tsx
│   ├── hooks/
│   │   ├── useDisputes.ts      # Fetch disputes
│   │   ├── useMetrics.ts       # Fetch metrics
│   │   └── useAuth.ts          # Authentication
│   ├── api/
│   │   └── client.ts           # API client (axios/fetch)
│   └── App.tsx
```

#### Example Component
```typescript
// DisputeList.tsx
import { useDisputes } from '../hooks/useDisputes';

export function DisputeList() {
  const { disputes, loading, error } = useDisputes();
  
  if (loading) return <div>Loading...</div>;
  if (error) return <div>Error: {error}</div>;
  
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Disputes</h1>
      <table className="w-full">
        <thead>
          <tr>
            <th>Date</th>
            <th>Amount</th>
            <th>Reason</th>
            <th>Status</th>
            <th>Decision</th>
            <th>Outcome</th>
          </tr>
        </thead>
        <tbody>
          {disputes.map(dispute => (
            <tr key={dispute.id}>
              <td>{dispute.created_at}</td>
              <td>${dispute.amount}</td>
              <td>{dispute.reason}</td>
              <td><StatusBadge status={dispute.status} /></td>
              <td>{dispute.decision?.decision}</td>
              <td>{dispute.outcome?.result}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

---

## Technology Stack (Final Decisions)

### Backend
- **Language**: Python 3.11+
- **Framework**: FastAPI 0.104+
- **ORM**: SQLAlchemy 2.0 (async)
- **Database**: PostgreSQL 15+
- **Task Queue**: Redis + arq (lightweight async queue)
- **Agent Framework**: LangGraph 0.2+
- **LLM**: OpenAI GPT-4o-mini (or Ollama for local)

### Frontend
- **Framework**: React 18+
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **State Management**: React Query (TanStack Query)
- **Routing**: React Router
- **HTTP Client**: Axios

### Infrastructure
- **Containerization**: Docker + Docker Compose
- **Development**: Local Docker
- **Production**: Railway (or Fly.io)
- **Database Hosting**: Neon.tech (free tier) or Railway Postgres
- **Frontend Hosting**: Vercel (free tier)

### Observability
- **Logging**: Python logging (JSON format)
- **Tracing**: LangSmith (free tier)
- **Errors**: Sentry (free tier)
- **Metrics**: Simple DB queries (no Prometheus yet)

---

## Project Structure

```
chargebackmvp/
├── backend/
│   ├── src/
│   │   ├── domain/                 # Domain layer
│   │   │   ├── entities/
│   │   │   │   ├── dispute.py
│   │   │   │   ├── evidence.py
│   │   │   │   └── decision.py
│   │   │   ├── services/
│   │   │   │   └── decision_service.py
│   │   │   └── repositories/
│   │   │       └── dispute_repository.py (interface)
│   │   ├── application/            # Application layer
│   │   │   ├── use_cases/
│   │   │   │   ├── process_dispute.py
│   │   │   │   ├── get_disputes.py
│   │   │   │   └── get_metrics.py
│   │   │   └── events/
│   │   │       └── dispute_events.py
│   │   ├── infrastructure/         # Infrastructure layer
│   │   │   ├── database/
│   │   │   │   ├── models.py       # SQLAlchemy models
│   │   │   │   ├── repositories.py # Implementations
│   │   │   │   └── migrations/     # Alembic
│   │   │   ├── stripe/
│   │   │   │   └── client.py
│   │   │   ├── llm/
│   │   │   │   ├── openai_client.py
│   │   │   │   └── ollama_client.py
│   │   │   └── queue/
│   │   │       └── redis_queue.py
│   │   ├── agents/                 # Agent layer
│   │   │   ├── orchestrator.py
│   │   │   ├── prompts.py
│   │   │   └── state.py
│   │   ├── api/                    # API layer
│   │   │   ├── routes/
│   │   │   │   ├── webhooks.py
│   │   │   │   ├── disputes.py
│   │   │   │   ├── auth.py
│   │   │   │   └── metrics.py
│   │   │   ├── dependencies.py
│   │   │   └── middleware.py
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── api/
│   │   └── App.tsx
│   ├── public/
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml
├── docker-compose.prod.yml
├── .env.example
└── README.md
```

---

## Data Flow Examples

### Example 1: Dispute Created (Happy Path)

1. **Customer disputes charge on Stripe**
2. **Stripe sends webhook** → `POST /webhooks/stripe`
3. **Webhook handler**:
   - Validates signature
   - Extracts dispute ID
   - Enqueues task: `process_dispute(dispute_id)`
   - Returns 200 OK
4. **Worker picks up task**:
   - Calls `ProcessDisputeUseCase.execute(dispute_id)`
5. **Use case orchestrates**:
   - Fetches dispute from Stripe API
   - Creates domain entity
   - Saves to database
   - Triggers agent workflow
6. **Agent workflow**:
   - Classifies dispute (LLM call)
   - Gathers evidence (Stripe API calls)
   - Makes decision (LLM call)
   - Builds evidence (LLM call)
7. **Use case continues**:
   - Submits evidence to Stripe API
   - Updates dispute status
   - Saves to database
   - Publishes event
8. **Frontend polls** → Shows updated dispute

---

### Example 2: User Views Dashboard

1. **User navigates to dashboard**
2. **Frontend calls** → `GET /api/metrics`
3. **API handler**:
   - Authenticates user (JWT)
   - Calls `GetDisputeMetricsUseCase.execute(user_id)`
4. **Use case**:
   - Queries database for user's disputes
   - Calculates metrics (win rate, recovered amount, etc.)
   - Returns `DisputeMetrics` object
5. **API returns JSON**
6. **Frontend renders** metrics widgets

---

## Security Architecture

### Authentication
- JWT tokens (access + refresh)
- Stored in httpOnly cookies
- 15-minute access token expiry
- 7-day refresh token expiry

### Authorization
- User can only access their own disputes
- Middleware checks user_id on all requests
- Stripe OAuth for merchant connection

### Data Protection
- HTTPS only (enforced)
- Database encryption at rest (Postgres native)
- Stripe API keys in environment variables
- No credit card data stored (PCI-DSS not needed)

### Webhook Security
- Stripe signature verification
- Replay attack prevention (timestamp check)
- Rate limiting (10 requests/second per IP)

---

## Deployment Architecture

### Local Development
```yaml
# docker-compose.yml
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: chargebackmvp
      POSTGRES_USER: dev
      POSTGRES_PASSWORD: dev
    ports:
      - "5432:5432"
  
  redis:
    image: redis:7
    ports:
      - "6379:6379"
  
  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgresql://dev:dev@postgres:5432/chargebackmvp
      REDIS_URL: redis://redis:6379
      STRIPE_API_KEY: sk_test_...
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis
  
  worker:
    build: ./backend
    command: python -m arq worker
    environment:
      DATABASE_URL: postgresql://dev:dev@postgres:5432/chargebackmvp
      REDIS_URL: redis://redis:6379
    depends_on:
      - postgres
      - redis
  
  frontend:
    build: ./frontend
    ports:
      - "5173:5173"
    environment:
      VITE_API_URL: http://localhost:8000
```

### Production (Railway)
- **Service 1**: Backend API (FastAPI)
- **Service 2**: Worker (arq)
- **Service 3**: Postgres (managed)
- **Service 4**: Redis (managed)
- **Frontend**: Deployed to Vercel (separate)

**Environment Variables** (Railway):
```
DATABASE_URL=postgresql://...  # Auto-provided by Railway
REDIS_URL=redis://...          # Auto-provided by Railway
STRIPE_API_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
JWT_SECRET=...
OPENAI_API_KEY=sk-...          # Or omit for Ollama
```

---

## Scalability Considerations (Future)

### Current Limits (MVP)
- 10 merchants
- 1000 disputes/month total
- Single server
- No caching

### When to Scale (Later)
- **Database**: Migrate to Railway Pro or AWS RDS
- **Workers**: Add more worker containers
- **Caching**: Add Redis caching layer
- **CDN**: Add Cloudflare for frontend
- **Monitoring**: Upgrade to paid observability

**Don't optimize prematurely** - current architecture handles MVP scale easily.

---

## Testing Strategy

### Unit Tests
- Domain entities (pure logic)
- Use cases (mocked dependencies)
- Repositories (in-memory DB)

### Integration Tests
- API endpoints (TestClient)
- Database operations (test DB)
- Stripe API (mocked with responses)

### E2E Tests
- Full workflow (webhook → processing → submission)
- Use Stripe test mode
- Docker Compose test environment

### Manual Testing
- Stripe test disputes
- Dashboard UI flows
- Error scenarios

**Coverage Target**: 70%+ (focus on critical paths)

---

## Monitoring & Observability

### Logging
```python
import structlog

logger = structlog.get_logger()

logger.info(
    "dispute_processed",
    dispute_id=dispute.id,
    decision=decision.decision,
    confidence=decision.confidence,
    duration_ms=elapsed_ms
)
```

### Tracing (LangSmith)
```python
from langsmith import traceable

@traceable(name="process_dispute")
async def process_dispute(dispute_id: str):
    # Automatically traced
    pass
```

### Metrics (Simple Queries)
```sql
-- Win rate
SELECT 
  COUNT(*) FILTER (WHERE status = 'won') * 100.0 / COUNT(*) as win_rate
FROM disputes
WHERE created_at > NOW() - INTERVAL '30 days';

-- Revenue recovered
SELECT SUM(amount) 
FROM disputes 
WHERE status = 'won' 
  AND created_at > NOW() - INTERVAL '30 days';
```

---

## Key Architectural Decisions

1. ✅ **Domain-Driven Design** - Clear separation of concerns
2. ✅ **FastAPI** - Modern, async, great DX
3. ✅ **PostgreSQL** - Reliable, easy migration path
4. ✅ **LangGraph** - Purpose-built for agent workflows
5. ✅ **Docker** - Consistent dev/prod environments
6. ✅ **Railway** - Easiest deployment for MVP
7. ✅ **React + Tailwind** - Fast UI development
8. ✅ **JWT Auth** - Simple, stateless
9. ✅ **Redis Queue** - Async processing for webhooks
10. ✅ **LangSmith** - Essential for debugging agents

---

**CTO Approval**: ✅ Architecture locked, ready for implementation
