from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api import analytics, deals, fba, inventory, listings, settings_api
from app.logging_config import configure_logging


configure_logging()

app = FastAPI(
    title="FlipEngine API",
    version=__version__,
    description="Retail clearance arbitrage bot backend.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok", "version": __version__}


app.include_router(deals.router, prefix="/api/deals", tags=["deals"])
app.include_router(inventory.router, prefix="/api/inventory", tags=["inventory"])
app.include_router(listings.router, prefix="/api/listings", tags=["listings"])
app.include_router(fba.router, prefix="/api/fba", tags=["fba"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["analytics"])
app.include_router(settings_api.router, prefix="/api/settings", tags=["settings"])
