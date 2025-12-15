"""
Celery tasks module.
"""

from app.tasks.celery_app import celery_app
from app.tasks.video_tasks import process_video, generate_thumbnails
from app.tasks.search_tasks import index_material, reindex_all_materials
from app.tasks.notification_tasks import send_email_notification

__all__ = [
    "celery_app",
    "process_video",
    "generate_thumbnails",
    "index_material",
    "reindex_all_materials",
    "send_email_notification",
]
