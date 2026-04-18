from __future__ import annotations

import asyncio
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import httpx
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings
from app.logging_config import get_logger

log = get_logger("scrapers")


USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_2) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPad; CPU OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:119.0) Gecko/20100101 Firefox/119.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6_1) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Windows NT 10.0; rv:121.0) Gecko/20100101 Firefox/121.0",
]


@dataclass
class DealResult:
    title: str
    retailer: str
    retailer_url: str
    original_price: float
    clearance_price: float
    upc: str | None = None
    ean: str | None = None
    brand: str | None = None
    category: str | None = None
    image_url: str | None = None
    in_stock: bool = True
    store_location: str | None = None

    @property
    def discount_pct(self) -> float:
        if not self.original_price:
            return 0.0
        return round(
            (self.original_price - self.clearance_price) / self.original_price * 100, 2
        )


@dataclass
class ProductDetails:
    title: str
    url: str
    upc: str | None = None
    ean: str | None = None
    brand: str | None = None
    category: str | None = None
    image_url: str | None = None
    weight_oz: float | None = None
    dimensions_inches: dict | None = None
    attributes: dict = field(default_factory=dict)


class RetailerScraper(ABC):
    """Base class for retailer clearance scrapers.

    Subclasses implement retailer-specific parsing. This class provides rate
    limiting, user-agent rotation, retries, and error-safe parsing helpers.
    """

    retailer: str = ""

    def __init__(self, proxy: str | None = None) -> None:
        self.proxy = proxy or settings.scraper_proxy_url
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> RetailerScraper:
        kwargs: dict = {
            "timeout": httpx.Timeout(30.0, connect=10.0),
            "follow_redirects": True,
            "headers": self._default_headers(),
        }
        if self.proxy:
            kwargs["proxy"] = self.proxy
        self._client = httpx.AsyncClient(**kwargs)
        return self

    async def __aexit__(self, *_exc) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    def _default_headers(self) -> dict:
        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

    async def _throttle(self) -> None:
        delay = random.uniform(
            settings.scraper_min_delay_seconds, settings.scraper_max_delay_seconds
        )
        await asyncio.sleep(delay)

    async def fetch(self, url: str, **kwargs) -> httpx.Response:
        if not self._client:
            raise RuntimeError("Scraper must be used inside an async context manager")

        await self._throttle()
        headers = {**self._default_headers(), **kwargs.pop("headers", {})}
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=2, min=2, max=30),
            retry=retry_if_exception_type(
                (httpx.TransportError, httpx.HTTPStatusError, httpx.TimeoutException)
            ),
            reraise=True,
        ):
            with attempt:
                response = await self._client.get(url, headers=headers, **kwargs)
                if response.status_code >= 500:
                    response.raise_for_status()
                return response
        raise RuntimeError("unreachable")

    @abstractmethod
    async def scrape_clearance(self, categories: list[str] | None = None) -> list[DealResult]:
        """Return a list of clearance deals from the retailer."""

    @abstractmethod
    async def check_stock(self, url: str) -> bool:
        """Return True if the product at ``url`` is currently in stock."""

    @abstractmethod
    async def get_product_details(self, url: str) -> ProductDetails:
        """Fetch the product detail page and extract attributes."""
