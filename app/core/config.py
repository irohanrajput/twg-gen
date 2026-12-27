from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.constants import JWT_SECRET_MIN_LENGTH


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    database_url: str
    jwt_secret: str = Field(min_length=JWT_SECRET_MIN_LENGTH)
    token_lifetime_days: int = Field(default=30, gt=0)
    order_step_seconds: int = Field(default=30, gt=0)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    site_host: str = "localhost"
    public_url: str = "http://localhost:8100"
    mcp_url: str = "http://localhost:8000/mcp"
    gemini_api_key: str
    gemini_model: str = "gemini-3.5-flash-lite"


settings = Settings()
