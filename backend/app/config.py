from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    # core
    database_url: str = "postgresql+psycopg2://user:pass@db:5432/flipengine"
    redis_url: str = "redis://redis:6379/0"
    log_level: str = "INFO"

    # Keepa
    keepa_api_key: str | None = None

    # eBay
    ebay_env: str = "production"
    ebay_client_id: str | None = None
    ebay_client_secret: str | None = None
    ebay_refresh_token: str | None = None
    ebay_ru_name: str | None = None

    # Amazon SP-API
    amazon_sp_api_refresh_token: str | None = None
    amazon_sp_api_client_id: str | None = None
    amazon_sp_api_client_secret: str | None = None
    amazon_seller_id: str | None = None
    amazon_marketplace_id: str = "ATVPDKIKX0DER"

    # Telegram
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None

    # Scraping
    scraper_proxy_url: str | None = None
    scraper_min_delay_seconds: float = 2.0
    scraper_max_delay_seconds: float = 5.0

    # Business defaults (overridable through settings table at runtime)
    default_min_roi: float = 30.0
    default_min_profit: float = 5.0
    default_max_sales_rank: int = 250_000
    default_ebay_sell_window_days: int = 14
    default_auto_price_drop_day: int = 10
    default_price_drop_percentage: float = 15.0

    @property
    def ebay_api_base(self) -> str:
        return (
            "https://api.ebay.com"
            if self.ebay_env == "production"
            else "https://api.sandbox.ebay.com"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
