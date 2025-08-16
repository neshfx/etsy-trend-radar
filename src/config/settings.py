from pydantic_settings import BaseSettings
from pydantic import Field, validator
from typing import List, Optional
import os


class Settings(BaseSettings):
    # Database Configuration
    database_url: str = Field(default="sqlite:///./etsy_trends.db", env="DATABASE_URL")
    
    # Scraping Configuration
    etsy_base_url: str = Field(default="https://www.etsy.com/search", env="ETSY_BASE_URL")
    scraping_delay_min: int = Field(default=2, env="SCRAPING_DELAY_MIN")
    scraping_delay_max: int = Field(default=5, env="SCRAPING_DELAY_MAX")
    max_pages_per_keyword: int = Field(default=3, env="MAX_PAGES_PER_KEYWORD")
    user_agents: str = Field(
        default="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        env="USER_AGENTS"
    )
    
    # Email Service Configuration
    beehiiv_api_key: Optional[str] = Field(default=None, env="BEEHIIV_API_KEY")
    beehiiv_publication_id: Optional[str] = Field(default=None, env="BEEHIIV_PUBLICATION_ID")
    mailerlite_api_key: Optional[str] = Field(default=None, env="MAILERLITE_API_KEY")
    mailerlite_group_id: Optional[str] = Field(default=None, env="MAILERLITE_GROUP_ID")
    
    # Email Settings
    from_email: str = Field(default="trends@etsyradar.com", env="FROM_EMAIL")
    to_email: str = Field(default="test@example.com", env="TO_EMAIL")
    email_provider: str = Field(default="beehiiv", env="EMAIL_PROVIDER")
    
    # Scheduling Configuration
    scraping_schedule: str = Field(default="0 7 * * *", env="SCRAPING_SCHEDULE")
    analysis_schedule: str = Field(default="30 7 * * *", env="ANALYSIS_SCHEDULE")
    email_schedule: str = Field(default="0 8 * * *", env="EMAIL_SCHEDULE")
    timezone: str = Field(default="UTC", env="TIMEZONE")
    
    # API Configuration
    api_secret_key: str = Field(default="change-this-secret-key", env="API_SECRET_KEY")
    api_title: str = Field(default="Etsy Trend Radar API", env="API_TITLE")
    api_version: str = Field(default="1.0.0", env="API_VERSION")
    debug: bool = Field(default=True, env="DEBUG")
    
    # Logging Configuration
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="logs/etsy_trends.log", env="LOG_FILE")
    
    # Default Keywords
    default_keywords: str = Field(
        default="handmade jewelry,vintage clothing,home decor,custom gifts,art prints",
        env="DEFAULT_KEYWORDS"
    )
    
    @validator("email_provider")
    def validate_email_provider(cls, v):
        if v not in ["beehiiv", "mailerlite"]:
            raise ValueError("email_provider must be either 'beehiiv' or 'mailerlite'")
        return v
    
    @validator("log_level")
    def validate_log_level(cls, v):
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"log_level must be one of: {valid_levels}")
        return v.upper()
    
    def get_keywords_list(self) -> List[str]:
        return [kw.strip() for kw in self.default_keywords.split(",") if kw.strip()]
    
    def get_user_agents_list(self) -> List[str]:
        return [ua.strip() for ua in self.user_agents.split(",") if ua.strip()]
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()

# Ensure log directory exists
os.makedirs(os.path.dirname(settings.log_file), exist_ok=True)