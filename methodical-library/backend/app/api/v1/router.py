"""
API v1 router that combines all endpoint routers.
"""

from fastapi import APIRouter

from app.api.v1 import (
    auth,
    users,
    materials,
    categories,
    tags,
    ratings,
    comments,
    collections,
    search,
    upload,
)

api_router = APIRouter()

# Include all routers
api_router.include_router(
    auth.router,
    prefix="/v1/auth",
    tags=["Аутентификация"],
)

api_router.include_router(
    users.router,
    prefix="/v1/users",
    tags=["Пользователи"],
)

api_router.include_router(
    materials.router,
    prefix="/v1/materials",
    tags=["Материалы"],
)

api_router.include_router(
    categories.router,
    prefix="/v1/categories",
    tags=["Категории"],
)

api_router.include_router(
    tags.router,
    prefix="/v1/tags",
    tags=["Теги"],
)

api_router.include_router(
    ratings.router,
    prefix="/v1/ratings",
    tags=["Рейтинги"],
)

api_router.include_router(
    comments.router,
    prefix="/v1/comments",
    tags=["Комментарии"],
)

api_router.include_router(
    collections.router,
    prefix="/v1/collections",
    tags=["Коллекции"],
)

api_router.include_router(
    search.router,
    prefix="/v1/search",
    tags=["Поиск"],
)

api_router.include_router(
    upload.router,
    prefix="/v1/upload",
    tags=["Загрузка файлов"],
)
