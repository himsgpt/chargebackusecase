"""
FastAPI application entry point
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from .config import settings
from .infrastructure.database.models import Base
from .infrastructure.database.connection import engine

# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.environment == "production" else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle management - startup and shutdown"""
    # Startup
    logger.info(f"Starting application in {settings.environment} mode")
    logger.info(f"LLM Provider: {settings.llm_provider}")
    logger.info(f"LangSmith Tracing: {settings.langchain_tracing_v2}")
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created/verified")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")
    await engine.dispose()


# Create FastAPI app
app = FastAPI(
    title="Chargeback MVP API",
    description="AI-powered chargeback dispute automation",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite dev server
        "http://localhost:3000",  # Alternative frontend port
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "environment": settings.environment,
        "llm_provider": settings.llm_provider,
        "langsmith_tracing": settings.langchain_tracing_v2,
    }


# Test endpoint to verify LLM is working
@app.get("/test/llm")
async def test_llm():
    """Test LLM connection"""
    try:
        from .infrastructure.llm.client import get_llm_client
        from langchain_core.messages import HumanMessage
        
        client = get_llm_client()
        chat_model = client.get_chat_model(temperature=0.0)
        
        # Simple test prompt
        response = await chat_model.ainvoke([
            HumanMessage(content="Say 'LLM is working!' in exactly 4 words.")
        ])
        
        return {
            "status": "success",
            "provider": settings.llm_provider,
            "model": settings.groq_model if settings.llm_provider == "groq" else settings.openai_model,
            "response": response.content,
        }
    except Exception as e:
        logger.error(f"LLM test failed: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
        }


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Chargeback MVP API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
    }


# Import and include routers (we'll add these next)
# from .api.routes import webhooks, disputes, auth, metrics
# app.include_router(webhooks.router, prefix="/webhooks", tags=["webhooks"])
# app.include_router(disputes.router, prefix="/api/disputes", tags=["disputes"])
# app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
# app.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.environment == "development",
    )
