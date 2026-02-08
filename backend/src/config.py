"""
Configuration management using Pydantic Settings.
All environment variables are loaded and validated here.
"""
from typing import Optional, Literal
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Database
    database_url: str = Field(..., env="DATABASE_URL")
    redis_url: str = Field(..., env="REDIS_URL")
    
    # Stripe
    stripe_api_key: str = Field(..., env="STRIPE_API_KEY")
    stripe_webhook_secret: str = Field("", env="STRIPE_WEBHOOK_SECRET")
    
    # LLM Provider Configuration
    llm_provider: Literal["groq", "openai", "ollama"] = Field("groq", env="LLM_PROVIDER")
    
    # Groq
    groq_api_key: Optional[str] = Field(None, env="GROQ_API_KEY")
    groq_model: str = Field("llama-3.1-70b-versatile", env="GROQ_MODEL")
    
    # OpenAI
    openai_api_key: Optional[str] = Field(None, env="OPENAI_API_KEY")
    openai_model: str = Field("gpt-4o-mini", env="OPENAI_MODEL")
    
    # Ollama
    ollama_base_url: str = Field("http://ollama:11434", env="OLLAMA_BASE_URL")
    ollama_model: str = Field("llama3.1:8b", env="OLLAMA_MODEL")
    
    # LangSmith (Tracing & Observability)
    langchain_tracing_v2: bool = Field(True, env="LANGCHAIN_TRACING_V2")
    langchain_api_key: Optional[str] = Field(None, env="LANGCHAIN_API_KEY")
    langchain_project: str = Field("chargeback-mvp", env="LANGCHAIN_PROJECT")
    langchain_endpoint: str = Field("https://api.smith.langchain.com", env="LANGCHAIN_ENDPOINT")
    
    # JWT
    jwt_secret: str = Field(..., env="JWT_SECRET")
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60 * 24  # 24 hours
    
    # API
    api_host: str = Field("0.0.0.0", env="API_HOST")
    api_port: int = Field(8000, env="API_PORT")
    
    # Environment
    environment: Literal["development", "staging", "production"] = Field("development", env="ENVIRONMENT")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_llm_config() -> dict:
    """Get LLM configuration based on selected provider"""
    if settings.llm_provider == "groq":
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is required when using Groq provider")
        return {
            "provider": "groq",
            "api_key": settings.groq_api_key,
            "model": settings.groq_model,
        }
    elif settings.llm_provider == "openai":
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when using OpenAI provider")
        return {
            "provider": "openai",
            "api_key": settings.openai_api_key,
            "model": settings.openai_model,
        }
    elif settings.llm_provider == "ollama":
        return {
            "provider": "ollama",
            "base_url": settings.ollama_base_url,
            "model": settings.ollama_model,
        }
    else:
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")
