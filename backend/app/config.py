from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://user:password@localhost/taskflow"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    backend_url: str = "http://localhost:8000"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = False
    enable_debug_endpoints: bool = False

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
