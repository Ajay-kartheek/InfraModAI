from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://username:password@localhost:5432/inframodai"
    
    # JWT
    jwt_secret_key: str = "your-super-secret-jwt-key-change-this-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30
    
    # Google OAuth
    google_client_id: str
    google_client_secret: str
    
    # CORS
    frontend_url: str = "http://localhost:3000"
    
    # Environment
    environment: str = "development"
    
    # Encryption
    encryption_key: str = "your-32-byte-encryption-key-change-this"
    
    # Rate Limiting
    rate_limit_per_minute: int = 10

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()