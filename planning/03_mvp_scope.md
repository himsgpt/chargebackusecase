# MVP Scope Definition

## Ruthless Prioritization Framework

**Goal**: Ship working product in 4 weeks that generates first revenue

**Principle**: If it doesn't directly contribute to recovering a chargeback, cut it.

---

## In Scope (MUST HAVE)

### 1. Core Dispute Processing Flow

#### Webhook Receiver
- ✅ Receive `charge.dispute.created` from Stripe
- ✅ Parse dispute object
- ✅ Store in database
- ✅ Trigger agent workflow

#### Dispute Classifier
- ✅ Identify dispute reason (fraud, product_not_received, etc.)
- ✅ Extract key data (amount, deadline, customer info)
- ✅ Categorize by type

#### Evidence Collector
- ✅ Fetch transaction details from Stripe
- ✅ Pull customer history (if available)
- ✅ Gather shipping info (if product_not_received)
- ✅ Compile communication logs

#### Decision Agent
- ✅ Analyze evidence quality
- ✅ Decide: FIGHT or ACCEPT
- ✅ Calculate confidence score
- ✅ Generate explanation

#### Evidence Builder
- ✅ Format evidence for Stripe API
- ✅ Map fields correctly (customer_name, product_description, etc.)
- ✅ Include relevant documents
- ✅ Generate compelling narrative

#### Submission Handler
- ✅ Submit evidence to Stripe via API
- ✅ Handle API errors gracefully
- ✅ Update dispute status
- ✅ Log submission

#### Status Tracker
- ✅ Poll Stripe for dispute updates
- ✅ Detect resolution (won/lost)
- ✅ Update database
- ✅ Calculate win rate

---

### 2. Minimal Dashboard

#### Authentication
- ✅ Simple email/password login
- ✅ Stripe OAuth for merchant connection
- ✅ Session management

#### Disputes List View
- ✅ Table of all disputes
- ✅ Columns: Date, Amount, Reason, Status, Decision, Outcome
- ✅ Filter by status (pending, submitted, won, lost)
- ✅ Sort by date/amount

#### Dispute Detail View
- ✅ Full dispute information
- ✅ Evidence collected
- ✅ AI decision explanation
- ✅ Submission status
- ✅ Outcome (if resolved)

#### Metrics Dashboard
- ✅ Total disputes processed
- ✅ Win rate %
- ✅ Total recovered amount
- ✅ This month's stats

#### Settings Page
- ✅ Stripe connection status
- ✅ Webhook URL
- ✅ Basic preferences (auto-submit on/off)

---

### 3. Backend API

#### Endpoints (FastAPI)
```
POST   /webhooks/stripe          # Receive Stripe webhooks
GET    /api/disputes             # List disputes
GET    /api/disputes/{id}        # Get dispute details
POST   /api/disputes/{id}/submit # Manual submit (if auto-submit off)
GET    /api/metrics              # Dashboard metrics
POST   /api/auth/login           # Login
POST   /api/auth/register        # Register
GET    /api/stripe/connect       # Stripe OAuth
```

#### Database Schema (Postgres)
```sql
-- Users (merchants)
CREATE TABLE users (
  id UUID PRIMARY KEY,
  email VARCHAR(255) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  stripe_account_id VARCHAR(255),
  stripe_access_token TEXT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Disputes
CREATE TABLE disputes (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  stripe_dispute_id VARCHAR(255) UNIQUE NOT NULL,
  stripe_charge_id VARCHAR(255) NOT NULL,
  amount INTEGER NOT NULL,
  currency VARCHAR(3) DEFAULT 'usd',
  reason VARCHAR(100),
  status VARCHAR(50),
  deadline TIMESTAMP,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Evidence
CREATE TABLE evidence (
  id UUID PRIMARY KEY,
  dispute_id UUID REFERENCES disputes(id),
  evidence_data JSONB,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Decisions
CREATE TABLE decisions (
  id UUID PRIMARY KEY,
  dispute_id UUID REFERENCES disputes(id),
  decision VARCHAR(20), -- 'fight' or 'accept'
  confidence FLOAT,
  reasoning TEXT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Submissions
CREATE TABLE submissions (
  id UUID PRIMARY KEY,
  dispute_id UUID REFERENCES disputes(id),
  submitted_at TIMESTAMP DEFAULT NOW(),
  stripe_response JSONB,
  status VARCHAR(50)
);

-- Outcomes
CREATE TABLE outcomes (
  id UUID PRIMARY KEY,
  dispute_id UUID REFERENCES disputes(id),
  result VARCHAR(20), -- 'won' or 'lost'
  resolved_at TIMESTAMP,
  created_at TIMESTAMP DEFAULT NOW()
);
```

---

### 4. Agent System (LangGraph)

#### Workflow Graph
```
START
  ↓
[Classify Dispute]
  ↓
[Gather Evidence]
  ↓
[Make Decision]
  ↓
Decision == 'accept' ? → [Skip Submission] → END
  ↓
Decision == 'fight' ? → [Build Evidence]
  ↓
[Submit to Stripe]
  ↓
[Update Status]
  ↓
END
```

#### Agent Prompts (Simple, Effective)

**Classifier Prompt**:
```
You are a chargeback dispute classifier.

Dispute Data:
- Reason: {reason}
- Amount: {amount}
- Customer: {customer_name}
- Product: {product_description}

Task: Identify the dispute type and extract key facts.

Output JSON:
{
  "type": "fraud" | "product_not_received" | "product_unacceptable" | "other",
  "key_facts": ["fact1", "fact2"],
  "complexity": "simple" | "complex"
}
```

**Decision Prompt**:
```
You are a chargeback dispute decision agent.

Evidence Available:
{evidence_summary}

Task: Decide if we should fight this dispute.

Consider:
- Evidence strength (do we have proof?)
- Win probability (based on similar cases)
- Amount (is it worth the effort?)

Output JSON:
{
  "decision": "fight" | "accept",
  "confidence": 0.0-1.0,
  "reasoning": "brief explanation"
}
```

**Evidence Builder Prompt**:
```
You are a chargeback evidence writer.

Dispute: {dispute_reason}
Available Data: {evidence_data}

Task: Write compelling evidence for Stripe.

Format:
{
  "customer_name": "...",
  "product_description": "...",
  "customer_communication": "...",
  "shipping_tracking_number": "...",
  "refund_policy": "..."
}

Be factual, concise, and persuasive.
```

---

### 5. Infrastructure

#### Development
- ✅ Docker Compose setup
- ✅ Postgres container
- ✅ Redis container (for task queue)
- ✅ FastAPI app container
- ✅ React dev server

#### Production (Railway)
- ✅ FastAPI service
- ✅ Postgres database
- ✅ Worker service (agent processing)
- ✅ Environment variables management

#### Observability
- ✅ Python logging (structured JSON)
- ✅ LangSmith tracing (free tier)
- ✅ Basic error tracking (Sentry free tier)

---

## Out of Scope (NOT IN MVP)

### Features to Skip

#### ❌ Multi-Processor Support
- Only Stripe for MVP
- Add PayPal/Square later

#### ❌ Advanced Evidence Types
- No file uploads (images, PDFs)
- No email parsing
- No CRM integrations
- Keep it simple: use Stripe data only

#### ❌ Team Features
- No multi-user accounts
- No role-based access
- No collaboration tools
- Single merchant per account

#### ❌ Advanced Analytics
- No charts/graphs
- No trend analysis
- No ML-based insights
- Just basic metrics

#### ❌ Customization
- No custom rules engine
- No prompt editing
- No workflow customization
- One workflow for all

#### ❌ Notifications
- No email alerts
- No Slack integration
- No SMS notifications
- Check dashboard manually

#### ❌ Billing System
- No automated invoicing
- No payment collection
- Manual invoicing for first customers
- Add Stripe billing later

#### ❌ Mobile App
- Web only
- Responsive design is enough

#### ❌ API for Customers
- No public API
- No webhooks for customers
- Internal use only

#### ❌ White-Label
- No custom branding
- No reseller features

---

## MVP User Journey

### Onboarding (5 minutes)
1. Merchant visits landing page
2. Clicks "Start Free Trial"
3. Creates account (email + password)
4. Connects Stripe via OAuth
5. Configures webhook (copy-paste URL)
6. Done - system starts monitoring

### Daily Usage (Zero Touch)
1. Customer disputes charge on Stripe
2. Stripe sends webhook to our system
3. Agent processes dispute automatically
4. Evidence submitted to Stripe
5. Merchant gets email: "Dispute handled"
6. Merchant checks dashboard for details

### Weekly Check-In
1. Merchant logs into dashboard
2. Reviews disputes processed
3. Sees win rate and recovered amount
4. Checks any disputes needing manual input (edge cases)

---

## Technical Constraints

### Performance
- Process dispute in <60 seconds
- Dashboard loads in <2 seconds
- Handle 100 disputes/day per merchant

### Reliability
- 99% uptime (Railway SLA)
- No data loss (Postgres backups)
- Graceful error handling

### Security
- HTTPS only
- Encrypted database
- Secure Stripe OAuth
- Password hashing (bcrypt)
- No credit card data storage

### Scalability (Not a Priority)
- Support 10 merchants initially
- Optimize later if needed

---

## Success Criteria for MVP

### Functional
- ✅ Receives Stripe webhooks reliably
- ✅ Processes disputes end-to-end
- ✅ Submits evidence to Stripe successfully
- ✅ Tracks outcomes accurately
- ✅ Dashboard shows correct data

### Business
- ✅ Win rate > 40% (vs 30% manual baseline)
- ✅ Processing time < 1 hour (vs 3 hours manual)
- ✅ Zero manual intervention for 80% of disputes
- ✅ Customer can understand what happened

### Technical
- ✅ No critical bugs
- ✅ Handles Stripe API errors gracefully
- ✅ Logs are useful for debugging
- ✅ Can deploy updates without downtime

---

## Build Phases (4 Weeks)

### Week 1: Foundation
**Goal**: Local development environment working

- [ ] Repo setup + Docker Compose
- [ ] FastAPI skeleton with routes
- [ ] Postgres schema + migrations
- [ ] Stripe webhook endpoint (test mode)
- [ ] Basic React dashboard scaffold
- [ ] Authentication (login/register)

**Deliverable**: Can receive test webhooks and store in DB

---

### Week 2: Agent Workflow
**Goal**: Core AI logic working

- [ ] LangGraph orchestrator setup
- [ ] Classifier agent (prompt + logic)
- [ ] Evidence collector (Stripe API calls)
- [ ] Decision agent (fight/accept logic)
- [ ] Evidence builder agent
- [ ] Store results in database

**Deliverable**: Process test dispute end-to-end (no submission yet)

---

### Week 3: Integration
**Goal**: Full automation working

- [ ] Stripe evidence submission API
- [ ] Submission handler with error handling
- [ ] Outcome polling (check dispute status)
- [ ] Dashboard dispute list view
- [ ] Dashboard dispute detail view
- [ ] Metrics calculation

**Deliverable**: Fully automated dispute handling in test mode

---

### Week 4: Polish & Deploy
**Goal**: Production-ready MVP

- [ ] Error handling improvements
- [ ] Logging and observability
- [ ] Dashboard UI polish
- [ ] Stripe OAuth for onboarding
- [ ] Deploy to Railway
- [ ] Test with real Stripe test disputes
- [ ] Documentation (setup guide)

**Deliverable**: Live product ready for beta users

---

## Post-MVP Roadmap (Not Now, But Soon)

### Version 1.1 (Month 2)
- Email notifications
- Manual evidence upload
- Better error messages
- Billing integration (Stripe Checkout)

### Version 1.2 (Month 3)
- Advanced analytics dashboard
- Win rate by dispute type
- Custom decision rules
- Bulk actions

### Version 2.0 (Month 6)
- PayPal integration
- Team accounts
- API for customers
- Zapier integration

---

## What We're NOT Building (Ever)

- ❌ Fraud prevention (Stripe Radar does this)
- ❌ Payment processing (we're not a processor)
- ❌ Accounting integration (out of scope)
- ❌ Customer support ticketing (not our job)
- ❌ Inventory management (unrelated)

**Focus**: Chargeback dispute automation ONLY

---

## Key Decisions Locked

1. ✅ **Stripe only** for MVP (no multi-processor)
2. ✅ **No file uploads** (use Stripe data only)
3. ✅ **Single-user accounts** (no teams)
4. ✅ **Auto-submit by default** (merchant can disable)
5. ✅ **Web dashboard only** (no mobile app)
6. ✅ **Manual billing** for first customers (automate later)
7. ✅ **LangGraph** for orchestration (not custom framework)
8. ✅ **PostgreSQL** for database (not MongoDB)
9. ✅ **Railway** for hosting (not AWS/GCP)
10. ✅ **React + Tailwind** for frontend (not Vue/Angular)

---

## Scope Creep Prevention

### How to Say No

**When someone suggests a feature**:
1. Ask: "Does this directly help recover chargebacks?"
2. Ask: "Can we launch without this?"
3. Ask: "Will customers pay more for this?"
4. If all answers are "no" → add to backlog, don't build now

**Examples**:
- "Can we add Slack notifications?" → No, check dashboard
- "Can we support PayPal?" → No, Stripe only for MVP
- "Can we add charts?" → No, simple metrics are enough
- "Can we customize the AI prompts?" → No, one workflow for all

### The MVP Test
**Before adding anything, ask**:
> "If we removed this, would the product still recover chargebacks?"

If yes → it's optional, cut it.

---

## Final Scope Summary

**What We're Building**:
A simple web app that automatically handles Stripe chargeback disputes using AI, with a dashboard to track results.

**What We're NOT Building**:
Everything else.

**Time to Ship**: 4 weeks
**Cost to Build**: $0-50
**Complexity**: Low (intentionally)

---

**CTO Approval**: ✅ Scope locked, ready for architecture design
