# app/config.py
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional

# Resolve project root: this file is in /app, so parent is project root
PROJECT_ROOT = Path(__file__).parent.parent

class Settings(BaseSettings):
    # Required
    groq_api_key: str
    database_url: str 
    
    # Optional with defaults
    log_level: str = "INFO"
    service_name: str = "deadline-service"
    api_version: str = "0.1.0"

    # Outlook (Microsoft Graph) OAuth settings for personal account
    outlook_client_id: str
    outlook_client_secret: str
    outlook_redirect_uri: str
    outlook_scopes: str = "Calendars.ReadWrite"

    # NOTE: ms_graph_tenant_id is NOT needed for personal accounts (use /common endpoint)
    # If you still want to keep it for flexibility, mark as Optional:
    # ms_graph_tenant_id: Optional[str] = None

    class Config:
        env_file = PROJECT_ROOT / ".env"
        env_file_encoding = "utf-8"
        # extra = "forbid"  # this is default — so all .env keys must be declared above

# Instantiate safely
settings = Settings()