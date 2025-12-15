"""
Pydantic schemas for request/response validation.
"""

from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserProfile,
    UserInDB,
)
from app.schemas.auth import (
    Token,
    TokenPayload,
    LoginRequest,
    RegisterRequest,
    GoogleAuthRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
)
from app.schemas.material import (
    MaterialCreate,
    MaterialUpdate,
    MaterialResponse,
    MaterialList,
    MaterialDetail,
    MaterialFileResponse,
)
from app.schemas.category import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    CategoryTree,
)
from app.schemas.tag import (
    TagCreate,
    TagResponse,
)
from app.schemas.rating import (
    RatingCreate,
    RatingUpdate,
    RatingResponse,
)
from app.schemas.comment import (
    CommentCreate,
    CommentUpdate,
    CommentResponse,
)
from app.schemas.collection import (
    CollectionCreate,
    CollectionUpdate,
    CollectionResponse,
)
from app.schemas.common import (
    PaginationParams,
    PaginatedResponse,
    MessageResponse,
)

__all__ = [
    # User
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "UserProfile",
    "UserInDB",
    # Auth
    "Token",
    "TokenPayload",
    "LoginRequest",
    "RegisterRequest",
    "GoogleAuthRequest",
    "PasswordResetRequest",
    "PasswordResetConfirm",
    # Material
    "MaterialCreate",
    "MaterialUpdate",
    "MaterialResponse",
    "MaterialList",
    "MaterialDetail",
    "MaterialFileResponse",
    # Category
    "CategoryCreate",
    "CategoryUpdate",
    "CategoryResponse",
    "CategoryTree",
    # Tag
    "TagCreate",
    "TagResponse",
    # Rating
    "RatingCreate",
    "RatingUpdate",
    "RatingResponse",
    # Comment
    "CommentCreate",
    "CommentUpdate",
    "CommentResponse",
    # Collection
    "CollectionCreate",
    "CollectionUpdate",
    "CollectionResponse",
    # Common
    "PaginationParams",
    "PaginatedResponse",
    "MessageResponse",
]
