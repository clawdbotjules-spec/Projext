from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "flipengine",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.tasks.scraping",
        "app.tasks.monitoring",
        "app.tasks.escalation",
        "app.tasks.reporting",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)


celery_app.conf.beat_schedule = {
    "scrape-retailers": {
        "task": "app.tasks.scraping.scrape_all_retailers",
        "schedule": crontab(minute=0, hour="6,10,14,18,22"),
    },
    "monitor-ebay": {
        "task": "app.tasks.monitoring.monitor_ebay_listings",
        "schedule": crontab(minute=30, hour="*/6"),
    },
    "check-escalation": {
        "task": "app.tasks.escalation.check_escalation_deadlines",
        "schedule": crontab(minute=15),
    },
    "auto-price-drop": {
        "task": "app.tasks.escalation.auto_price_drop",
        "schedule": crontab(minute=0, hour="*/12"),
    },
    "daily-summary": {
        "task": "app.tasks.reporting.send_daily_summary_task",
        "schedule": crontab(minute=0, hour=21),
    },
    "refresh-price-analysis": {
        "task": "app.tasks.monitoring.refresh_price_analysis",
        "schedule": crontab(minute=0, hour=3),
    },
    "cleanup-old-deals": {
        "task": "app.tasks.reporting.cleanup_old_deals",
        "schedule": crontab(minute=0, hour=4, day_of_week=0),
    },
}
