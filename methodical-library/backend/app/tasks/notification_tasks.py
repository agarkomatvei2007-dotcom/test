"""
Notification Celery tasks.
"""

from celery import shared_task
from typing import List, Optional


@shared_task
def send_email_notification(
    to_email: str,
    subject: str,
    template: str,
    context: dict,
):
    """
    Send email notification.

    Args:
        to_email: Recipient email
        subject: Email subject
        template: Template name
        context: Template context variables
    """
    from app.config import settings

    if not settings.smtp_host or not settings.smtp_user:
        print(f"Email not configured. Would send to {to_email}: {subject}")
        return {"status": "skipped", "reason": "not_configured"}

    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    from jinja2 import Environment, FileSystemLoader

    # Load template
    env = Environment(loader=FileSystemLoader("app/templates/email"))
    try:
        template_obj = env.get_template(f"{template}.html")
        html_content = template_obj.render(**context)
    except Exception:
        # Fallback to simple text
        html_content = f"<p>{context.get('message', subject)}</p>"

    # Create message
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from
    msg["To"] = to_email

    msg.attach(MIMEText(html_content, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            server.starttls()
            server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)

        return {"status": "sent", "to": to_email}

    except Exception as e:
        return {"status": "error", "error": str(e)}


@shared_task
def send_material_published_notification(material_id: int):
    """Notify author that their material was published."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.material import Material
    from app.models.notification import Notification, NotificationType

    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)

    with Session(engine) as session:
        material = session.query(Material).filter(Material.id == material_id).first()

        if not material:
            return {"status": "not_found"}

        # Create in-app notification
        notification = Notification(
            user_id=material.author_id,
            type=NotificationType.MATERIAL_APPROVED,
            title_ru=f"Материал опубликован",
            title_kk=f"Материал жарияланды",
            message_ru=f'Ваш материал "{material.title_ru}" одобрен и опубликован.',
            message_kk=f'Сіздің "{material.title_ru}" материалыңыз мақұлданды және жарияланды.',
            link=f"/materials/{material.slug}",
            related_id=material.id,
            related_type="material",
        )
        session.add(notification)
        session.commit()

        # Send email if enabled
        if material.author.email_notifications:
            send_email_notification.delay(
                material.author.email,
                f"Материал опубликован: {material.title_ru}",
                "material_published",
                {
                    "user_name": material.author.full_name or material.author.username,
                    "material_title": material.title_ru,
                    "material_url": f"{settings.frontend_url}/materials/{material.slug}",
                },
            )

        return {"status": "notified", "user_id": material.author_id}


@shared_task
def send_material_rejected_notification(material_id: int, reason: str):
    """Notify author that their material was rejected."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.material import Material
    from app.models.notification import Notification, NotificationType

    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)

    with Session(engine) as session:
        material = session.query(Material).filter(Material.id == material_id).first()

        if not material:
            return {"status": "not_found"}

        notification = Notification(
            user_id=material.author_id,
            type=NotificationType.MATERIAL_REJECTED,
            title_ru="Материал отклонён",
            title_kk="Материал қабылданбады",
            message_ru=f'Материал "{material.title_ru}" отклонён. Причина: {reason}',
            message_kk=f'"{material.title_ru}" материалы қабылданбады. Себебі: {reason}',
            link=f"/profile/materials/{material.id}",
            related_id=material.id,
            related_type="material",
        )
        session.add(notification)
        session.commit()

        return {"status": "notified", "user_id": material.author_id}


@shared_task
def send_new_comment_notification(comment_id: int):
    """Notify material author about new comment."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.comment import Comment
    from app.models.notification import Notification, NotificationType

    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)

    with Session(engine) as session:
        comment = session.query(Comment).filter(Comment.id == comment_id).first()

        if not comment:
            return {"status": "not_found"}

        material = comment.material

        # Don't notify if author commented on their own material
        if comment.user_id == material.author_id:
            return {"status": "skipped", "reason": "self_comment"}

        notification = Notification(
            user_id=material.author_id,
            type=NotificationType.MATERIAL_COMMENT,
            title_ru="Новый комментарий",
            title_kk="Жаңа пікір",
            message_ru=f'{comment.user.username} оставил комментарий к "{material.title_ru}"',
            message_kk=f'{comment.user.username} "{material.title_ru}" материалына пікір қалдырды',
            link=f"/materials/{material.slug}#comment-{comment.id}",
            related_id=comment.id,
            related_type="comment",
        )
        session.add(notification)
        session.commit()

        return {"status": "notified"}


@shared_task
def send_weekly_digest():
    """Send weekly digest to all users with email notifications enabled."""
    from sqlalchemy import create_engine, func
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.user import User
    from app.models.material import Material, MaterialStatus
    from datetime import datetime, timedelta

    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)

    week_ago = datetime.utcnow() - timedelta(days=7)

    with Session(engine) as session:
        # Get popular materials from last week
        popular_materials = (
            session.query(Material)
            .filter(
                Material.status == MaterialStatus.PUBLISHED,
                Material.published_at >= week_ago,
            )
            .order_by(Material.views_count.desc())
            .limit(10)
            .all()
        )

        if not popular_materials:
            return {"status": "skipped", "reason": "no_materials"}

        # Get users with notifications enabled
        users = (
            session.query(User)
            .filter(
                User.is_active == True,
                User.email_notifications == True,
                User.is_banned == False,
            )
            .all()
        )

        sent_count = 0
        for user in users:
            send_email_notification.delay(
                user.email,
                "Еженедельный дайджест - Методическая копилка",
                "weekly_digest",
                {
                    "user_name": user.full_name or user.username,
                    "materials": [
                        {
                            "title": m.title_ru,
                            "url": f"{settings.frontend_url}/materials/{m.slug}",
                            "views": m.views_count,
                            "rating": float(m.rating_avg),
                        }
                        for m in popular_materials
                    ],
                },
            )
            sent_count += 1

        return {"status": "sent", "users_count": sent_count}


@shared_task
def mark_notifications_read(user_id: int, notification_ids: Optional[List[int]] = None):
    """Mark notifications as read."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from datetime import datetime
    from app.config import settings
    from app.models.notification import Notification

    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)

    with Session(engine) as session:
        query = session.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_read == False,
        )

        if notification_ids:
            query = query.filter(Notification.id.in_(notification_ids))

        updated = query.update(
            {"is_read": True, "read_at": datetime.utcnow()},
            synchronize_session=False,
        )
        session.commit()

        return {"status": "updated", "count": updated}
