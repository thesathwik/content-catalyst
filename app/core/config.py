"""
Configuration management for Content Catalyst AI
Handles all application settings, model paths, and environment variables
"""

import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field
from enum import Enum

class Environment(str, Enum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"
    TESTING = "testing"

class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Application
    app_name: str = Field(default="Content Catalyst AI", env="APP_NAME")
    app_version: str = Field(default="0.1.0", env="APP_VERSION")
    environment: Environment = Field(default=Environment.DEVELOPMENT, env="ENVIRONMENT")
    debug: bool = Field(default=True, env="DEBUG")
    
    # Database
    database_url: str = Field(default="sqlite:///./contentai.db", env="DATABASE_URL")
    
    # Model Configuration
    models_directory: str = Field(default="models", env="MODELS_DIR")
    phi3_model_name: str = Field(default="phi3-mini-4k-instruct-q4.gguf", env="PHI3_MODEL")
    max_tokens: int = Field(default=2048, env="MAX_TOKENS")
    temperature: float = Field(default=0.7, env="TEMPERATURE")
    
    # Embedding Configuration
    embedding_model: str = Field(default="sentence-transformers/all-MiniLM-L6-v2", env="EMBEDDING_MODEL")
    embedding_dimension: int = Field(default=384, env="EMBEDDING_DIM")
    chunk_size: int = Field(default=500, env="CHUNK_SIZE")
    chunk_overlap: int = Field(default=50, env="CHUNK_OVERLAP")
    
    # Vector Database
    chroma_directory: str = Field(default="chroma_db", env="CHROMA_DIR")
    chroma_collection_name: str = Field(default="brand_voice", env="CHROMA_COLLECTION")
    
    # Web Scraping
    request_timeout: int = Field(default=30, env="REQUEST_TIMEOUT")
    max_retries: int = Field(default=3, env="MAX_RETRIES")
    user_agent: str = Field(
        default="ContentCatalystAI/1.0 (+https://github.com/content-catalyst)", 
        env="USER_AGENT"
    )
    
    # Content Generation
    article_target_words: int = Field(default=400, env="ARTICLE_TARGET_WORDS")
    tweet_max_chars: int = Field(default=280, env="TWEET_MAX_CHARS")
    linkedin_max_chars: int = Field(default=3000, env="LINKEDIN_MAX_CHARS")
    
    # Scheduling
    competitor_check_interval: int = Field(default=24, env="COMPETITOR_CHECK_HOURS")  # hours
    retrain_interval: int = Field(default=168, env="RETRAIN_INTERVAL_HOURS")  # 1 week
    
    # API Configuration
    api_host: str = Field(default="127.0.0.1", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    api_reload: bool = Field(default=True, env="API_RELOAD")
    
    # Streamlit Configuration
    streamlit_host: str = Field(default="127.0.0.1", env="STREAMLIT_HOST")
    streamlit_port: int = Field(default=8501, env="STREAMLIT_PORT")
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="logs/content_catalyst.log", env="LOG_FILE")
    
    # Performance
    max_concurrent_requests: int = Field(default=10, env="MAX_CONCURRENT_REQUESTS")
    cache_ttl: int = Field(default=3600, env="CACHE_TTL")  # seconds
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

# Global settings instance
settings = Settings()

# Model Paths Configuration
class ModelPaths:
    """Centralized model path management"""
    
    @staticmethod
    def get_models_directory() -> Path:
        """Get the models directory path"""
        path = Path(settings.models_directory)
        path.mkdir(exist_ok=True)
        return path
    
    @staticmethod
    def get_phi3_model_path() -> Path:
        """Get the Phi-3 model file path"""
        return ModelPaths.get_models_directory() / settings.phi3_model_name
    
    @staticmethod
    def get_chroma_directory() -> Path:
        """Get the Chroma vector database directory"""
        path = Path(settings.chroma_directory)
        path.mkdir(exist_ok=True)
        return path
    
    @staticmethod
    def validate_model_files() -> dict:
        """Validate that all required model files exist"""
        phi3_path = ModelPaths.get_phi3_model_path()
        
        return {
            "phi3_model": {
                "path": str(phi3_path),
                "exists": phi3_path.exists(),
                "size_mb": phi3_path.stat().st_size / (1024*1024) if phi3_path.exists() else 0
            }
        }

# Prompt Templates Configuration
class PromptTemplates:
    """Centralized prompt templates for different tasks"""
    
    BRAND_VOICE_ANALYSIS = """
    Analyze the following text and identify the brand voice characteristics:
    
    Text: {text}
    
    Extract:
    1. Tone (formal, casual, friendly, professional, etc.)
    2. Style (conversational, technical, storytelling, etc.)
    3. Key themes and messages
    4. Writing patterns and preferences
    
    Respond in JSON format with clear categories.
    """
    
    ARTICLE_GENERATION = """
    Write a {word_count}-word article with the following specifications:
    
    Topic: {topic}
    Target Audience: {audience}
    Brand Voice: {brand_voice}
    Key Points: {key_points}
    
    The article should match the brand voice and include:
    - Engaging headline
    - Clear introduction
    - Well-structured body with subheadings
    - Strong conclusion with call-to-action
    
    Write in a {tone} tone and {style} style.
    """
    
    SOCIAL_ATOMIZATION = """
    Convert the following article into social media posts:
    
    Article: {article_content}
    Brand Voice: {brand_voice}
    
    Create:
    1. 3 Twitter posts (max 280 characters each)
    2. 1 LinkedIn post (max 3000 characters)
    
    Each post should:
    - Capture the main message
    - Include relevant hashtags
    - Match the brand voice
    - Be engaging and actionable
    """
    
    COMPETITOR_ANALYSIS = """
    Analyze this competitor article and extract:
    
    Article: {article_content}
    
    Extract:
    1. Main themes and topics
    2. Content strategy insights
    3. Key takeaways
    4. Sentiment (positive, neutral, negative)
    5. Target audience
    
    Provide insights in JSON format.
    """

# Validation functions
def validate_configuration():
    """Validate the current configuration"""
    issues = []
    
    # Check model files
    model_status = ModelPaths.validate_model_files()
    if not model_status["phi3_model"]["exists"]:
        issues.append("Phi-3 model file not found. Run 'python scripts/setup_models.py'")
    
    # Check directories
    required_dirs = [
        Path(settings.models_directory),
        Path(settings.chroma_directory),
        Path("logs")
    ]
    
    for dir_path in required_dirs:
        if not dir_path.exists():
            dir_path.mkdir(parents=True, exist_ok=True)
    
    # Check environment
    if settings.environment == Environment.PRODUCTION and settings.debug:
        issues.append("Debug mode should be disabled in production")
    
    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "model_status": model_status
    }

def get_config_summary():
    """Get a summary of current configuration"""
    return {
        "app": {
            "name": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
            "debug": settings.debug
        },
        "models": {
            "phi3_path": str(ModelPaths.get_phi3_model_path()),
            "embedding_model": settings.embedding_model,
            "max_tokens": settings.max_tokens
        },
        "database": {
            "url": settings.database_url,
            "chroma_dir": str(ModelPaths.get_chroma_directory())
        },
        "api": {
            "host": settings.api_host,
            "port": settings.api_port
        }
    }