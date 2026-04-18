from app.scrapers.base import DealResult, ProductDetails, RetailerScraper
from app.scrapers.cvs import CVSScraper
from app.scrapers.home_depot import HomeDepotScraper
from app.scrapers.target import TargetScraper
from app.scrapers.walgreens import WalgreensScraper
from app.scrapers.walmart import WalmartScraper

SCRAPERS: dict[str, type[RetailerScraper]] = {
    "walmart": WalmartScraper,
    "target": TargetScraper,
    "home_depot": HomeDepotScraper,
    "cvs": CVSScraper,
    "walgreens": WalgreensScraper,
}

__all__ = [
    "DealResult",
    "ProductDetails",
    "RetailerScraper",
    "SCRAPERS",
    "WalmartScraper",
    "TargetScraper",
    "HomeDepotScraper",
    "CVSScraper",
    "WalgreensScraper",
]
