# Chargeback MVP - Quick Start Guide

## 🚀 Getting Started (5 minutes)

### Prerequisites
- Docker Desktop installed and running
- Git (optional)

### Step 1: Start the Application

```bash
# Navigate to project directory
cd d:\Tech\GenAI\chargebackmvp

# Start all services
docker-compose up -d

# Check logs
docker-compose logs -f backend
```

### Step 2: Verify Everything Works

Open your browser:
- **API Health Check**: http://localhost:8000/health
- **API Docs**: http://localhost:8000/docs
- **Test LLM**: http://localhost:8000/test/llm

Expected response from `/health`:
```json
{
  "status": "healthy",
  "environment": "development",
  "llm_provider": "groq",
  "langsmith_tracing": true
}
```

Expected response from `/test/llm`:
```json
{
  "status": "success",
  "provider": "groq",
  "model": "llama-3.1-70b-versatile",
  "response": "LLM is working!"
}
```

### Step 3: Check Database

```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U dev -d chargebackmvp

# List tables
\dt

# Expected output:
# public | disputes | table | dev
# public | users    | table | dev

# Exit
\q
```

---

## 📁 Project Structure

```
chargebackmvp/
├── backend/
│   ├── src/
│   │   ├── domain/          # Business logic (entities, repositories)
│   │   ├── application/     # Use cases
│   │   ├── infrastructure/  # External services (DB, LLM, Stripe)
│   │   ├── agents/          # LangGraph agents
│   │   ├── api/             # FastAPI routes
│   │   ├── config.py        # Configuration
│   │   └── main.py          # App entry point
│   ├── Dockerfile
│   └── requirements.txt
│
├── docker-compose.yml       # Container orchestration
├── .env                     # Environment variables
└── README.md               # This file
```

---

## ⚙️ Configuration

### Environment Variables (.env)

**Database** (auto-configured):
- `DATABASE_URL` - PostgreSQL connection
- `REDIS_URL` - Redis connection

**LLM Provider** (configurable):
```bash
# Choose provider: groq, openai, ollama
LLM_PROVIDER=groq

# Groq (FREE - already configured with your key)
GROQ_API_KEY=
GROQ_MODEL=llama-3.1-70b-versatile

# OpenAI (if you want to switch)
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4o-mini

# Ollama (local - completely free)
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=llama3.1:8b
```

**LangSmith** (tracing):
```bash
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_key_here
LANGCHAIN_PROJECT=chargeback-mvp
```

**Stripe** (for testing):
```bash
STRIPE_API_KEY=sk_test_your_test_key
STRIPE_WEBHOOK_SECRET=whsec_your_secret
```

---

## 🧪 Testing the MVP

### 1. Test API Endpoints

Visit http://localhost:8000/docs to see all available endpoints.

### 2. Test LLM Provider

```bash
curl http://localhost:8000/test/llm
```

### 3. Test Database Connection

```bash
# View backend logs
docker-compose logs backend

# Should see: "Database tables created/verified"
```

---

## 🔧 Development Commands

### Start Services
```bash
docker-compose up -d          # Start all services in background
docker-compose up backend     # Start backend only (foreground)
```

### View Logs
```bash
docker-compose logs -f backend    # Backend logs
docker-compose logs -f worker     # Worker logs
docker-compose logs -f postgres   # Database logs
```

### Restart Service
```bash
docker-compose restart backend    # Restart after code changes
```

### Stop Services
```bash
docker-compose down              # Stop all services
docker-compose down -v           # Stop and remove volumes (⚠️ deletes data)
```

### Database Commands
```bash
# Access PostgreSQL
docker-compose exec postgres psql -U dev -d chargebackmvp

# Run migrations (when we add them)
docker-compose exec backend alembic upgrade head
```

---

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Find and kill process using port 8000
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Or change port in docker-compose.yml
ports:
  - "8001:8000"  # Use 8001 instead
```

### Database Connection Error
```bash
# Wait for PostgreSQL to be ready
docker-compose logs postgres

# Should see: "database system is ready to accept connections"

# Restart backend after PostgreSQL is ready
docker-compose restart backend
```

### LLM API Error
```bash
# Check your .env file
cat .env | grep GROQ_API_KEY

# Test Groq key manually
curl https://api.groq.com/openai/v1/models \
  -H "Authorization: Bearer "
```

### Module Not Found Error
```bash
# Rebuild Docker image
docker-compose build backend

# Restart
docker-compose up -d backend
```

---

## 🔄 Switching LLM Providers

### To OpenAI:
```bash
# Edit .env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your_key

# Restart
docker-compose restart backend worker
```

### To Ollama (Local):
```bash
# Start Ollama
docker-compose --profile local-llm up -d ollama

# Pull model
docker-compose exec ollama ollama pull llama3.1:8b

# Edit .env
LLM_PROVIDER=ollama

# Restart
docker-compose restart backend worker
```

---

## 📊 Monitoring

### LangSmith (Tracing)
1. Sign up at https://smith.langchain.com
2. Create project "chargeback-mvp"
3. Get API key
4. Update `.env`:
   ```bash
   LANGCHAIN_API_KEY=your_key_here
   ```
5. Restart services
6. View traces at https://smith.langchain.com

### Application Logs
```bash
# Structured logs in backend
docker-compose logs -f backend | grep "INFO"
```

---

## 📝 Next Steps

1. ✅ Verify setup works (health check, LLM test)
2. ⏭️ Add Stripe webhook endpoint
3. ⏭️ Implement agent workflow (LangGraph)
4. ⏭️ Add authentication
5. ⏭️ Build frontend dashboard

---

## 🆘 Need Help?

### Check Status
```bash
# Are all services running?
docker-compose ps

# Expected output:
# chargeback_api       running   0.0.0.0:8000->8000/tcp
# chargeback_db        running   0.0.0.0:5432->5432/tcp
# chargeback_redis     running   0.0.0.0:6379->6379/tcp
# chargeback_worker    running
```

### Reset Everything
```bash
# Nuclear option - start fresh
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d

# Check logs
docker-compose logs -f backend
```

---

## ✅ Current Status

- ✅ Docker environment configured
- ✅ PostgreSQL database ready
- ✅ Redis configured
- ✅ FastAPI backend running
- ✅ Multi-provider LLM support (Groq, OpenAI, Ollama)
- ✅ LangSmith tracing configured
- ✅ Domain-Driven Design structure
- ✅ Health check endpoint working
- ✅ LLM test endpoint working

---

## 🚀 You're Ready!

Your MVP foundation is set up and running. Next, we'll add:
- Stripe webhook integration
- Agent workflow (dispute processing)
- Authentication
- Frontend dashboard

**Test your setup now**: http://localhost:8000/health

If you see `"status": "healthy"`, you're good to go! 🎉
