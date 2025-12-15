"""
Search indexing Celery tasks.
"""

from celery import shared_task


@shared_task
def index_material(material_id: int):
    """Index a single material in Meilisearch."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.material import Material, MaterialStatus
    from app.services.search import SearchService

    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)

    search_service = SearchService()

    with Session(engine) as session:
        material = (
            session.query(Material)
            .filter(Material.id == material_id)
            .first()
        )

        if not material:
            return {"status": "not_found", "material_id": material_id}

        if material.status != MaterialStatus.PUBLISHED:
            # Remove from index if not published
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(search_service.delete_material(material_id))
            loop.close()
            return {"status": "removed", "material_id": material_id}

        # Build document for indexing
        doc = {
            "id": material.id,
            "title_ru": material.title_ru,
            "title_kk": material.title_kk or "",
            "description_ru": material.description_ru or "",
            "description_kk": material.description_kk or "",
            "material_type": material.material_type.value,
            "status": material.status.value,
            "language": material.language,
            "education_level": material.education_level or "",
            "subject": material.subject or "",
            "grade": material.grade or "",
            "author_id": material.author_id,
            "author_name": material.author.full_name or material.author.username if material.author else "",
            "rating_avg": float(material.rating_avg),
            "views_count": material.views_count,
            "downloads_count": material.downloads_count,
            "created_at": material.created_at.timestamp() if material.created_at else 0,
            "published_at": material.published_at.timestamp() if material.published_at else 0,
            "category_ids": [c.id for c in material.categories],
            "categories": [c.name_ru for c in material.categories],
            "tag_ids": [t.id for t in material.tags],
            "tags": [t.name_ru for t in material.tags],
        }

        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(search_service.index_material(doc))
        loop.close()

        return {"status": "indexed", "material_id": material_id}


@shared_task
def reindex_all_materials():
    """Reindex all published materials."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.material import Material, MaterialStatus
    from app.services.search import SearchService

    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)

    search_service = SearchService()

    # Clear existing index
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(search_service.rebuild_index(SearchService.INDEX_MATERIALS))

    with Session(engine) as session:
        # Get all published materials in batches
        batch_size = 100
        offset = 0
        total_indexed = 0

        while True:
            materials = (
                session.query(Material)
                .filter(Material.status == MaterialStatus.PUBLISHED)
                .offset(offset)
                .limit(batch_size)
                .all()
            )

            if not materials:
                break

            docs = []
            for material in materials:
                doc = {
                    "id": material.id,
                    "title_ru": material.title_ru,
                    "title_kk": material.title_kk or "",
                    "description_ru": material.description_ru or "",
                    "description_kk": material.description_kk or "",
                    "material_type": material.material_type.value,
                    "status": material.status.value,
                    "language": material.language,
                    "education_level": material.education_level or "",
                    "subject": material.subject or "",
                    "author_id": material.author_id,
                    "rating_avg": float(material.rating_avg),
                    "views_count": material.views_count,
                    "created_at": material.created_at.timestamp() if material.created_at else 0,
                    "published_at": material.published_at.timestamp() if material.published_at else 0,
                    "category_ids": [c.id for c in material.categories],
                    "tag_ids": [t.id for t in material.tags],
                }
                docs.append(doc)

            loop.run_until_complete(search_service.index_materials(docs))
            total_indexed += len(docs)
            offset += batch_size

    loop.close()

    return {"status": "completed", "total_indexed": total_indexed}


@shared_task
def index_user(user_id: int):
    """Index a user for author search."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.models.user import User
    from app.services.search import SearchService

    sync_url = settings.database_url.replace("+asyncpg", "")
    engine = create_engine(sync_url)

    search_service = SearchService()

    with Session(engine) as session:
        user = session.query(User).filter(User.id == user_id).first()

        if not user or not user.is_active or user.is_banned:
            return {"status": "skipped", "user_id": user_id}

        doc = {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name or "",
            "institution": user.institution or "",
            "region": user.region or "",
            "role": user.role.value,
            "is_verified": user.is_verified,
        }

        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(search_service.index_user(doc))
        loop.close()

        return {"status": "indexed", "user_id": user_id}
