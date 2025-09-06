"""
API Configuration Management
Environment-based configuration with sensible defaults
"""

import os
from typing import List, Optional
from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # API Settings
    API_VERSION: str = "4.0.0"
    API_TITLE: str = "HAMMS V4 Unified API"
    API_PREFIX: str = "/api/v4"
    DEBUG_MODE: bool = Field(default=False, env="DEBUG")
    
    # Server Settings
    HOST: str = Field(default="0.0.0.0", env="API_HOST")
    PORT: int = Field(default=8000, env="API_PORT")
    WORKERS: int = Field(default=4, env="API_WORKERS")
    
    # Redis Configuration
    REDIS_HOST: str = Field(default="localhost", env="REDIS_HOST")
    REDIS_PORT: int = Field(default=6379, env="REDIS_PORT")
    REDIS_PASSWORD: Optional[str] = Field(default=None, env="REDIS_PASSWORD")
    REDIS_DB: int = Field(default=0, env="REDIS_DB")
    REDIS_POOL_SIZE: int = Field(default=50, env="REDIS_POOL_SIZE")
    REDIS_POOL_MAX_SIZE: int = Field(default=100, env="REDIS_POOL_MAX_SIZE")
    REDIS_TTL_SECONDS: int = Field(default=3600, env="REDIS_TTL")  # 1 hour default
    
    # Database Configuration
    DATABASE_PATH: str = Field(
        default=os.path.expanduser("~/.music_player_qt/music_library.db"),
        env="DATABASE_PATH"
    )
    DB_POOL_SIZE: int = Field(default=20, env="DB_POOL_SIZE")
    DB_MAX_OVERFLOW: int = Field(default=40, env="DB_MAX_OVERFLOW")
    DB_POOL_TIMEOUT: int = Field(default=30, env="DB_POOL_TIMEOUT")
    
    # Performance Settings
    MAX_CONCURRENT_ANALYSES: int = Field(default=10, env="MAX_CONCURRENT_ANALYSES")
    ANALYSIS_TIMEOUT_SECONDS: int = Field(default=30, env="ANALYSIS_TIMEOUT")
    CACHE_ENABLED: bool = Field(default=True, env="CACHE_ENABLED")
    CACHE_TTL_SECONDS: int = Field(default=300, env="CACHE_TTL")  # 5 minutes
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = Field(default=True, env="RATE_LIMIT_ENABLED")
    RATE_LIMIT_CALLS: int = Field(default=100, env="RATE_LIMIT_CALLS")
    RATE_LIMIT_PERIOD: int = Field(default=60, env="RATE_LIMIT_PERIOD")  # seconds
    
    # CORS Settings
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"],
        env="CORS_ORIGINS"
    )
    CORS_ALLOW_CREDENTIALS: bool = Field(default=True, env="CORS_ALLOW_CREDENTIALS")
    
    # OpenAI Configuration
    OPENAI_API_KEY: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    OPENAI_MODEL: str = Field(default="gpt-4-turbo-preview", env="OPENAI_MODEL")
    OPENAI_MAX_TOKENS: int = Field(default=500, env="OPENAI_MAX_TOKENS")
    OPENAI_TEMPERATURE: float = Field(default=0.7, env="OPENAI_TEMPERATURE")
    
    # LLM Integration Settings
    LLM_ENABLED: bool = Field(default=True, env="LLM_ENABLED")
    LLM_CACHE_ENABLED: bool = Field(default=True, env="LLM_CACHE_ENABLED")
    LLM_TIMEOUT_SECONDS: int = Field(default=10, env="LLM_TIMEOUT")
    
    # Monitoring
    METRICS_ENABLED: bool = Field(default=True, env="METRICS_ENABLED")
    LOGGING_LEVEL: str = Field(default="INFO", env="LOGGING_LEVEL")
    LOG_FORMAT: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        env="LOG_FORMAT"
    )
    
    # Security
    SECRET_KEY: str = Field(
        default="change-me-in-production-9f8d7s6a5f4d3s2a1",
        env="SECRET_KEY"
    )
    API_KEY_ENABLED: bool = Field(default=False, env="API_KEY_ENABLED")
    API_KEYS: List[str] = Field(default=[], env="API_KEYS")
    
    # Vector Configuration
    VECTOR_DIMENSIONS: int = Field(default=15, env="VECTOR_DIMENSIONS")
    VECTOR_VERSION: str = Field(default="4.0", env="VECTOR_VERSION")
    
    # Batch Processing
    MAX_BATCH_SIZE: int = Field(default=100, env="MAX_BATCH_SIZE")
    BATCH_TIMEOUT_SECONDS: int = Field(default=60, env="BATCH_TIMEOUT")
    
    # File Processing
    MAX_FILE_SIZE_MB: int = Field(default=100, env="MAX_FILE_SIZE_MB")
    SUPPORTED_AUDIO_FORMATS: List[str] = Field(
        default=["mp3", "flac", "wav", "m4a", "ogg", "aiff"],
        env="SUPPORTED_AUDIO_FORMATS"
    )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        
        # Allow extra fields from environment
        extra = "allow"


# Create settings instance
settings = Settings()

# Validate critical settings
def validate_settings():
    """Validate critical configuration settings"""
    errors = []
    
    # Check Redis configuration
    if settings.REDIS_POOL_SIZE > settings.REDIS_POOL_MAX_SIZE:
        errors.append("REDIS_POOL_SIZE cannot be greater than REDIS_POOL_MAX_SIZE")
    
    # Check database path
    if not os.path.exists(os.path.dirname(settings.DATABASE_PATH)):
        try:
            os.makedirs(os.path.dirname(settings.DATABASE_PATH), exist_ok=True)
        except Exception as e:
            errors.append(f"Cannot create database directory: {e}")
    
    # Check OpenAI configuration if LLM is enabled
    if settings.LLM_ENABLED and not settings.OPENAI_API_KEY:
        errors.append("OPENAI_API_KEY is required when LLM_ENABLED is True")
    
    if errors:
        raise ValueError(f"Configuration errors: {'; '.join(errors)}")

# Run validation on import
try:
    validate_settings()
except ValueError as e:
    import logging
    logging.warning(f"Configuration validation warnings: {e}")