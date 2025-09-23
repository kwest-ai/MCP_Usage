from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    ENV: str = "dev"
    API_PREFIX: str = "/api/v1"
    DATABASE_URL: str
    MINIO_ENDPOINT: str
    MINIO_ACCESS_KEY: str
    MINIO_SECRET_KEY: str
    MINIO_SECURE: bool = False
    MINIO_BUCKET: str = "artifacts"
    # MCP targets - SuperGateway endpoints
    MCP_TIMEOUT_S: int = 1800
    PLAYWRIGHT_MCP_URL: str = "http://playwright-mcp-gateway:3001"
    APPIUM_MCP_URL: str = "http://appium-mcp-gateway:3002"
    SENTRY_DSN: str | None = None
    # LLM (Groq) configuration
    GROQ_API_KEY: str | None = None
    GROQ_MODEL: str = "qwen/qwen3-32b"

    class Config:
        env_file = ".env"

settings = Settings()