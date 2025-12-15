"""
Celery application configuration.
"""

from celery import Celery
from celery.schedules import crontab

from app.config import settings

# Create Celery app
celery_app = Celery(
    "methodical_library",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.tasks.video_tasks",
        "app.tasks.search_tasks",
        "app.tasks.notification_tasks",
    ],
)

# Celery configuration
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone=settings.timezone,
    enable_utc=True,

    # Task execution settings
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,

    # Result backend settings
    result_expires=3600,  # 1 hour

    # Task routing
    task_routes={
        "app.tasks.video_tasks.*": {"queue": "video"},
        "app.tasks.search_tasks.*": {"queue": "search"},
        "app.tasks.notification_tasks.*": {"queue": "notifications"},
    },

    # Task time limits
    task_soft_time_limit=600,  # 10 minutes
    task_time_limit=900,  # 15 minutes

    # Beat schedule for periodic tasks
    beat_schedule={
        # Reindex search every night at 3 AM
        "reindex-search-nightly": {
            "task": "app.tasks.search_tasks.reindex_all_materials",
            "schedule": crontab(hour=3, minute=0),
        },
        # Clean up old temp files every hour
        "cleanup-temp-files": {
            "task": "app.tasks.video_tasks.cleanup_temp_files",
            "schedule": crontab(minute=0),
        },
        # Send weekly digest
        "weekly-digest": {
            "task": "app.tasks.notification_tasks.send_weekly_digest",
            "schedule": crontab(hour=9, minute=0, day_of_week=1),  # Monday 9 AM
        },
    },
)


# Task error handling
@celery_app.task(bind=True)
def debug_task(self):
    """Debug task for testing."""
    print(f"Request: {self.request!r}")
    return "OK"
