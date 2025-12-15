"""
SQLAlchemy models for Methodical Library.
"""

from app.models.user import User
from app.models.material import Material, MaterialFile
from app.models.category import Category
from app.models.tag import Tag, MaterialTag
from app.models.rating import Rating
from app.models.comment import Comment
from app.models.collection import Collection, CollectionMaterial
from app.models.activity import ActivityLog
from app.models.favorite import Favorite
from app.models.notification import Notification

__all__ = [
    "User",
    "Material",
    "MaterialFile",
    "Category",
    "Tag",
    "MaterialTag",
    "Rating",
    "Comment",
    "Collection",
    "CollectionMaterial",
    "ActivityLog",
    "Favorite",
    "Notification",
]
