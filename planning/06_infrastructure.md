# Infrastructure Plan

## Infrastructure Philosophy

**Principles**:
1. **Start Local** - Develop on your machine, $0 cost
2. **Containerize Everything** - Docker for consistency
3. **Cloud When Ready** - Deploy only when you have beta users
4. **Managed Services** - Avoid DevOps complexity
5. **Free Tiers First** - Use free options until revenue justifies paid

---

## Phase 1: Local Development (Weeks 1-3)

### Development Environment

#### Your Machine Requirements
- **OS**: Windows/Mac/Linux (any)
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: 20GB free space
- **Docker**: Docker Desktop installed

#### Local Stack
```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    container_name: chargeback_db
    environment:
      POSTGRES_DB: chargebackmvp
      POSTGRES_USER: dev
      POSTGRES_PASSWORD: dev123
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U dev"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: chargeback_redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: chargeback_api
    environment:
      DATABASE_URL: postgresql://dev:dev123@postgres:5432/chargebackmvp
      REDIS_URL: redis://redis:6379/0
      STRIPE_API_KEY: ${STRIPE_API_KEY}
      STRIPE_WEBHOOK_SECRET: ${STRIPE_WEBHOOK_SECRET}
      JWT_SECRET: dev_jwt_secret_change_in_prod
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      ENVIRONMENT: development
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
      - /app/__pycache__
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    command: uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

  worker:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: chargeback_worker
    environment:
      DATABASE_URL: postgresql://dev:dev123@postgres:5432/chargebackmvp
      REDIS_URL: redis://redis:6379/0
      STRIPE_API_KEY: ${STRIPE_API_KEY}
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      ENVIRONMENT: development
    volumes:
      - ./backend:/app
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    command: python -m arq src.infrastructure.queue.worker.WorkerSettings

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.dev
    container_name: chargeback_ui
    environment:
      VITE_API_URL: http://localhost:8000
    ports:
      - "5173:5173"
    volumes:
      - ./frontend:/app
      - /app/node_modules
    command: npm run dev -- --host

  # Optional: Ollama for local LLM (if not using OpenAI)
  ollama:
    image: ollama/ollama:latest
    container_name: chargeback_ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    # Only start if you want local LLM
    profiles:
      - local-llm

volumes:
  postgres_data:
  redis_data:
  ollama_data:
```

#### Quick Start Commands
```bash
# Clone repo and setup
git init
git add .
git commit -m "Initial commit"

# Create .env file
cp .env.example .env
# Edit .env with your Stripe test keys

# Start all services
docker-compose up -d

# Check logs
docker-compose logs -f backend

# Run migrations
docker-compose exec backend alembic upgrade head

# Create first user
docker-compose exec backend python scripts/create_user.py

# Stop all services
docker-compose down

# Reset database (if needed)
docker-compose down -v
docker-compose up -d
```

#### Stripe Webhook Testing (Local)
**Option 1: ngrok (Recommended)**
```bash
# Install ngrok
# https://ngrok.com/download

# Expose local backend
ngrok http 8000

# Copy ngrok URL (e.g., https://abc123.ngrok.io)
# Add to Stripe webhook: https://abc123.ngrok.io/webhooks/stripe
```

**Option 2: Stripe CLI**
```bash
# Install Stripe CLI
# https://stripe.com/docs/stripe-cli

# Forward webhooks to local
stripe listen --forward-to localhost:8000/webhooks/stripe

# Use webhook signing secret from CLI output
```

#### Development Workflow
```bash
# Terminal 1: Backend logs
docker-compose logs -f backend

# Terminal 2: Worker logs
docker-compose logs -f worker

# Terminal 3: Frontend
cd frontend && npm run dev

# Terminal 4: Stripe webhook forwarding
stripe listen --forward-to localhost:8000/webhooks/stripe
```

---

## Phase 2: Beta Deployment (Week 4)

### Deployment Platform: Railway

**Why Railway?**
- ✅ $5 free credit/month
- ✅ Auto-deploy from GitHub
- ✅ Managed Postgres + Redis
- ✅ Zero DevOps knowledge needed
- ✅ Great developer experience
- ✅ Easy environment variables
- ✅ Built-in monitoring

**Cost**: $0-15/month (free tier covers MVP)

### Railway Setup

#### 1. Create Railway Project
```bash
# Install Railway CLI
npm i -g @railway/cli

# Login
railway login

# Initialize project
railway init

# Link to GitHub repo
railway link
```

#### 2. Add Services

**Service 1: PostgreSQL**
- Click "New" → "Database" → "PostgreSQL"
- Railway auto-provisions
- Connection string available as `DATABASE_URL`

**Service 2: Redis**
- Click "New" → "Database" → "Redis"
- Railway auto-provisions
- Connection string available as `REDIS_URL`

**Service 3: Backend API**
- Click "New" → "GitHub Repo"
- Select your repo
- Root directory: `/backend`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn src.main:app --host 0.0.0.0 --port $PORT`
- Add environment variables (see below)

**Service 4: Worker**
- Click "New" → "GitHub Repo"
- Select your repo (same repo, different service)
- Root directory: `/backend`
- Build command: `pip install -r requirements.txt`
- Start command: `python -m arq src.infrastructure.queue.worker.WorkerSettings`
- Add environment variables (same as backend)

#### 3. Environment Variables (Railway)
```bash
# Database (auto-provided by Railway)
DATABASE_URL=${{Postgres.DATABASE_URL}}
REDIS_URL=${{Redis.REDIS_URL}}

# Stripe (add manually)
STRIPE_API_KEY=sk_live_...  # Use live key for production
STRIPE_WEBHOOK_SECRET=whsec_...  # From Stripe dashboard

# JWT (generate random secret)
JWT_SECRET=<generate-random-string-64-chars>

# OpenAI (if using)
OPENAI_API_KEY=sk-...

# Environment
ENVIRONMENT=production

# Optional: LangSmith
LANGCHAIN_API_KEY=ls__...
LANGCHAIN_PROJECT=chargeback-mvp
LANGCHAIN_TRACING_V2=true
```

#### 4. Deploy
```bash
# Push to GitHub
git push origin main

# Railway auto-deploys
# Check logs in Railway dashboard
```

#### 5. Configure Stripe Webhook
```bash
# Get Railway backend URL (e.g., https://chargeback-api.railway.app)
# Add webhook in Stripe dashboard:
# URL: https://chargeback-api.railway.app/webhooks/stripe
# Events: charge.dispute.created, charge.dispute.updated
# Copy webhook signing secret to Railway env vars
```

---

### Frontend Deployment: Vercel

**Why Vercel?**
- ✅ Free tier (generous)
- ✅ Auto-deploy from GitHub
- ✅ Global CDN
- ✅ Zero config for React
- ✅ Custom domain support

**Cost**: $0/month

#### Vercel Setup
```bash
# Install Vercel CLI
npm i -g vercel

# Login
vercel login

# Deploy from frontend directory
cd frontend
vercel

# Follow prompts:
# - Link to GitHub repo
# - Framework: Vite
# - Build command: npm run build
# - Output directory: dist

# Add environment variable
vercel env add VITE_API_URL
# Value: https://chargeback-api.railway.app

# Deploy production
vercel --prod
```

#### Custom Domain (Optional)
```bash
# Add domain in Vercel dashboard
# Update DNS records (Vercel provides instructions)
# SSL auto-provisioned
```

---

## Database Strategy

### Schema Management (Alembic)

#### Initial Setup
```bash
# In backend directory
pip install alembic

# Initialize Alembic
alembic init alembic

# Edit alembic.ini
# sqlalchemy.url = postgresql://...

# Create first migration
alembic revision --autogenerate -m "Initial schema"

# Apply migration
alembic upgrade head
```

#### Migration Workflow
```bash
# After changing models
alembic revision --autogenerate -m "Add new field"

# Review generated migration
# Edit if needed

# Apply locally
alembic upgrade head

# Commit migration file
git add alembic/versions/*.py
git commit -m "Add migration"

# Push to GitHub
git push

# Railway auto-runs migrations on deploy
```

### Backup Strategy

#### Local Development
- Docker volumes persist data
- Manual backup: `docker-compose exec postgres pg_dump -U dev chargebackmvp > backup.sql`

#### Production (Railway)
- Railway auto-backups (daily)
- Manual backup via Railway dashboard
- Export to S3 (optional, later)

**Recovery**:
```bash
# Restore from backup
railway run psql $DATABASE_URL < backup.sql
```

---

## Monitoring & Observability

### Application Logs

#### Development
```bash
# View logs
docker-compose logs -f backend
docker-compose logs -f worker

# Search logs
docker-compose logs backend | grep "error"
```

#### Production (Railway)
- View logs in Railway dashboard
- Real-time log streaming
- Search and filter
- Download logs

### LangSmith (Agent Tracing)

**Setup**:
1. Sign up at https://smith.langchain.com
2. Create project: "chargeback-mvp"
3. Get API key
4. Add to environment variables:
```bash
LANGCHAIN_API_KEY=ls__...
LANGCHAIN_PROJECT=chargeback-mvp
LANGCHAIN_TRACING_V2=true
```

**Usage**:
- Automatic tracing of LangGraph workflows
- View agent decisions
- Debug LLM calls
- Track costs
- Analyze performance

**Free Tier**: 5,000 traces/month (enough for MVP)

### Error Tracking (Sentry)

**Setup**:
```bash
# Install Sentry SDK
pip install sentry-sdk[fastapi]

# In main.py
import sentry_sdk
sentry_sdk.init(
    dsn="https://...@sentry.io/...",
    environment="production",
    traces_sample_rate=0.1
)
```

**Free Tier**: 5,000 errors/month

### Uptime Monitoring

**Option 1: UptimeRobot (Free)**
- Monitor: https://chargeback-api.railway.app/health
- Check interval: 5 minutes
- Alert via email if down

**Option 2: Better Uptime (Free tier)**
- More features
- Status page
- Incident management

---

## Security

### SSL/TLS
- ✅ Railway: Auto-provisioned
- ✅ Vercel: Auto-provisioned
- ✅ Custom domain: Free Let's Encrypt cert

### Environment Variables
- ✅ Never commit to Git
- ✅ Use `.env` locally (gitignored)
- ✅ Use Railway/Vercel dashboards for production
- ✅ Rotate secrets quarterly

### Database Security
- ✅ Railway Postgres: Encrypted at rest
- ✅ SSL connections enforced
- ✅ Private network (not public internet)
- ✅ Strong passwords (auto-generated)

### API Security
- ✅ HTTPS only
- ✅ JWT authentication
- ✅ Rate limiting (10 req/sec per IP)
- ✅ CORS configured
- ✅ Stripe webhook signature verification

### Secrets Management
```bash
# .env.example (commit this)
STRIPE_API_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
OPENAI_API_KEY=sk-...
JWT_SECRET=change-me-in-production

# .env (DO NOT commit)
# Copy from .env.example and fill in real values
```

---

## Scaling Plan (Future)

### Current Capacity (MVP)
- **Requests**: 100 req/sec
- **Disputes**: 10,000/month
- **Users**: 50 merchants
- **Database**: 10GB
- **Cost**: $15-30/month

### When to Scale (Later)

#### At 100 Users
- Upgrade Railway plan ($20/month)
- Add Redis caching layer
- Optimize database queries

#### At 1,000 Users
- Migrate to dedicated database (AWS RDS or Railway Pro)
- Add CDN for static assets
- Implement horizontal scaling (multiple workers)

#### At 10,000 Users
- Move to AWS/GCP for better pricing
- Implement microservices (if needed)
- Add load balancer
- Dedicated DevOps engineer

**Don't optimize prematurely** - MVP infrastructure handles first 100 users easily.

---

## Cost Breakdown

### Phase 1: Local Development (Weeks 1-3)
| Item | Cost | Notes |
|------|------|-------|
| Development machine | $0 | Your laptop |
| Docker Desktop | $0 | Free |
| Stripe (test mode) | $0 | Free |
| OpenAI (testing) | $5 | ~5,000 test calls |
| **Total** | **$5** | |

### Phase 2: Beta Deployment (Week 4 - Month 3)
| Item | Cost | Notes |
|------|------|-------|
| Railway (backend + DB) | $0-15 | Free tier covers MVP |
| Vercel (frontend) | $0 | Free tier |
| Domain name | $12/year | .com |
| LangSmith | $0 | Free tier (5K traces) |
| Sentry | $0 | Free tier |
| OpenAI (production) | $10-50 | ~10-50K disputes |
| **Total** | **$10-65/month** | |

### Phase 3: Growth (Month 4-12)
| Item | Cost | Notes |
|------|------|-------|
| Railway | $20-50 | Pro plan |
| Vercel | $0-20 | Free or Pro |
| Database | $25 | Dedicated Postgres |
| OpenAI | $100-500 | Higher volume |
| Observability | $20 | Paid tiers |
| **Total** | **$165-615/month** | |

**Break-even**: 4-5 customers at $49/month base fee

---

## Infrastructure Checklist

### Week 1: Local Setup
- [ ] Install Docker Desktop
- [ ] Clone repo
- [ ] Create `.env` file with Stripe test keys
- [ ] Run `docker-compose up -d`
- [ ] Verify all services healthy
- [ ] Set up ngrok for webhooks
- [ ] Test Stripe webhook locally

### Week 4: Production Deployment
- [ ] Create Railway account
- [ ] Set up Postgres + Redis on Railway
- [ ] Deploy backend service
- [ ] Deploy worker service
- [ ] Configure environment variables
- [ ] Set up Stripe production webhook
- [ ] Deploy frontend to Vercel
- [ ] Configure custom domain (optional)
- [ ] Set up monitoring (UptimeRobot)
- [ ] Enable LangSmith tracing
- [ ] Test end-to-end in production

### Post-Launch: Maintenance
- [ ] Monitor logs daily (first week)
- [ ] Check error rates (Sentry)
- [ ] Review agent performance (LangSmith)
- [ ] Backup database weekly
- [ ] Update dependencies monthly
- [ ] Rotate secrets quarterly

---

## Disaster Recovery

### Scenarios & Responses

#### Database Failure
**Impact**: All data lost
**Likelihood**: Very low (Railway has backups)
**Recovery**:
1. Restore from Railway backup (1-click)
2. Verify data integrity
3. Resume operations
**RTO**: 1 hour
**RPO**: 24 hours (daily backups)

#### API Downtime
**Impact**: Can't process new disputes
**Likelihood**: Low (Railway 99.9% uptime)
**Recovery**:
1. Check Railway status page
2. Restart service if needed
3. Stripe queues webhooks (retries for 3 days)
**RTO**: 5 minutes

#### Worker Failure
**Impact**: Disputes not processed
**Likelihood**: Medium (code bugs)
**Recovery**:
1. Check logs for errors
2. Fix bug and redeploy
3. Reprocess failed disputes from queue
**RTO**: 1-2 hours

#### Stripe API Outage
**Impact**: Can't fetch data or submit evidence
**Likelihood**: Very low (Stripe 99.99% uptime)
**Recovery**:
1. Wait for Stripe to recover
2. Retry failed operations automatically
**RTO**: Depends on Stripe

---

## Key Infrastructure Decisions

1. ✅ **Docker Compose** for local development
2. ✅ **Railway** for backend hosting (not AWS/GCP/Azure)
3. ✅ **Vercel** for frontend hosting (not Netlify/Cloudflare)
4. ✅ **PostgreSQL** for database (not MySQL/MongoDB)
5. ✅ **Redis** for task queue (not RabbitMQ/Kafka)
6. ✅ **LangSmith** for agent observability (not custom)
7. ✅ **Sentry** for error tracking (not Rollbar/Bugsnag)
8. ✅ **Alembic** for migrations (not raw SQL)
9. ✅ **ngrok** for local webhook testing (not localtunnel)
10. ✅ **Start local, deploy when ready** (not cloud-first)

---

**CTO Approval**: ✅ Infrastructure plan locked, ready for implementation
