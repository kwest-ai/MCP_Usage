"""
Configuration management using Pydantic Settings.
All configuration is loaded from environment variables.
"""

import base64
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )
    
    # API Configuration
    app_env: str = Field(default="dev", description="Application environment")
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8080, description="API port")
    cors_origins: List[str] = Field(default=["http://localhost:3000", "http://localhost:3001", "http://localhost:3002"], description="CORS allowed origins")
    
    # JWT Authentication
    jwt_public_key_base64: Optional[str] = Field(default=None, description="JWT public key (base64 encoded)")
    jwt_audience: str = Field(default="qa-app", description="JWT audience")
    jwt_issuer: str = Field(default="https://auth.local/", description="JWT issuer")
    
    # PostgreSQL
    pg_host: str = Field(default="postgres", description="PostgreSQL host")
    pg_port: int = Field(default=5432, description="PostgreSQL port")
    pg_db: str = Field(default="qa", description="PostgreSQL database name")
    pg_user: str = Field(default="qa_user", description="PostgreSQL username")
    pg_password: str = Field(default="qa_pass", description="PostgreSQL password")
    
    # Redis
    redis_url: str = Field(default="redis://redis:6379/0", description="Redis connection URL")
    
    # MinIO/S3
    s3_endpoint: str = Field(default="http://minio:9000", description="S3 endpoint URL")
    s3_region: str = Field(default="us-east-1", description="S3 region")
    s3_access_key: str = Field(default="minioadmin", description="S3 access key")
    s3_secret_key: str = Field(default="minioadmin", description="S3 secret key")
    s3_bucket: str = Field(default="qa-artifacts", description="S3 bucket name")
    s3_secure: bool = Field(default=False, description="Use HTTPS for S3")
    
    # VNC Configuration
    vnc_ws_proxy_url: str = Field(default="ws://api:8080/vnc-proxy", description="VNC WebSocket proxy URL")
    vnc_token_secret: str = Field(default="change-me", description="VNC token signing secret")
    vnc_session_ttl_seconds: int = Field(default=900, description="VNC session TTL in seconds")
    
    # External AI Service API Keys
    groq_api_key: Optional[str] = Field(default=None, description="Groq API key for AI services")
    hugging_face_api_key: Optional[str] = Field(default=None, description="Hugging Face API key for model services")
    
    # Playwright Browsers
    playwright_browsers: str = Field(default="chromium,firefox,webkit", description="Enabled Playwright browsers")
    
    @property
    def database_url(self) -> str:
        """Get PostgreSQL connection URL."""
        return f"postgresql://{self.pg_user}:{self.pg_password}@{self.pg_host}:{self.pg_port}/{self.pg_db}"
    
    @property
    def jwt_public_key(self) -> Optional[str]:
        """Decode JWT public key from base64."""
        if self.jwt_public_key_base64:
            return base64.b64decode(self.jwt_public_key_base64).decode('utf-8')
        return None
    
    @property
    def enabled_browsers(self) -> List[str]:
        """Get list of enabled browsers."""
        return [browser.strip() for browser in self.playwright_browsers.split(',')]


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get settings singleton."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings