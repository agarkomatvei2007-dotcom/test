"""
Search service using Meilisearch.
"""

from typing import Any, Dict, List, Optional

import meilisearch
from meilisearch.errors import MeilisearchApiError

from app.config import settings


class SearchService:
    """Service for full-text search using Meilisearch."""

    # Index names
    INDEX_MATERIALS = "materials"
    INDEX_USERS = "users"
    INDEX_COLLECTIONS = "collections"

    def __init__(self):
        self.client = meilisearch.Client(
            settings.meilisearch_url,
            settings.meilisearch_key,
        )
        self._ensure_indexes()

    def _ensure_indexes(self) -> None:
        """Ensure required indexes exist with proper settings."""
        try:
            # Materials index
            self._create_index_if_not_exists(
                self.INDEX_MATERIALS,
                primary_key="id",
                searchable_attributes=[
                    "title_ru",
                    "title_kk",
                    "description_ru",
                    "description_kk",
                    "author_name",
                    "tags",
                    "categories",
                ],
                filterable_attributes=[
                    "material_type",
                    "status",
                    "language",
                    "education_level",
                    "subject",
                    "category_ids",
                    "tag_ids",
                    "author_id",
                    "rating_avg",
                    "created_at",
                ],
                sortable_attributes=[
                    "rating_avg",
                    "views_count",
                    "downloads_count",
                    "created_at",
                    "published_at",
                ],
                ranking_rules=[
                    "words",
                    "typo",
                    "proximity",
                    "attribute",
                    "sort",
                    "exactness",
                    "rating_avg:desc",
                    "views_count:desc",
                ],
            )

            # Users index (for author search)
            self._create_index_if_not_exists(
                self.INDEX_USERS,
                primary_key="id",
                searchable_attributes=["username", "full_name", "institution"],
                filterable_attributes=["role", "region", "is_verified"],
            )

            # Collections index
            self._create_index_if_not_exists(
                self.INDEX_COLLECTIONS,
                primary_key="id",
                searchable_attributes=["title_ru", "title_kk", "description_ru"],
                filterable_attributes=["user_id", "is_public", "is_featured"],
                sortable_attributes=["materials_count", "views_count", "created_at"],
            )
        except MeilisearchApiError as e:
            print(f"Meilisearch setup error: {e}")

    def _create_index_if_not_exists(
        self,
        index_name: str,
        primary_key: str,
        searchable_attributes: Optional[List[str]] = None,
        filterable_attributes: Optional[List[str]] = None,
        sortable_attributes: Optional[List[str]] = None,
        ranking_rules: Optional[List[str]] = None,
    ) -> None:
        """Create index with settings if it doesn't exist."""
        try:
            # Create or get index
            self.client.create_index(index_name, {"primaryKey": primary_key})
        except MeilisearchApiError:
            pass  # Index already exists

        index = self.client.index(index_name)

        # Update settings
        settings_update = {}
        if searchable_attributes:
            settings_update["searchableAttributes"] = searchable_attributes
        if filterable_attributes:
            settings_update["filterableAttributes"] = filterable_attributes
        if sortable_attributes:
            settings_update["sortableAttributes"] = sortable_attributes
        if ranking_rules:
            settings_update["rankingRules"] = ranking_rules

        if settings_update:
            index.update_settings(settings_update)

    async def index_material(self, material_data: Dict[str, Any]) -> None:
        """
        Index a material for search.

        Args:
            material_data: Material data dict with searchable fields
        """
        index = self.client.index(self.INDEX_MATERIALS)
        index.add_documents([material_data])

    async def index_materials(self, materials: List[Dict[str, Any]]) -> None:
        """Bulk index materials."""
        if not materials:
            return
        index = self.client.index(self.INDEX_MATERIALS)
        index.add_documents(materials)

    async def update_material(self, material_id: int, data: Dict[str, Any]) -> None:
        """Update indexed material."""
        data["id"] = material_id
        index = self.client.index(self.INDEX_MATERIALS)
        index.update_documents([data])

    async def delete_material(self, material_id: int) -> None:
        """Remove material from index."""
        index = self.client.index(self.INDEX_MATERIALS)
        index.delete_document(material_id)

    async def search_materials(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        sort: Optional[List[str]] = None,
        page: int = 1,
        per_page: int = 20,
    ) -> Dict[str, Any]:
        """
        Search materials.

        Args:
            query: Search query
            filters: Filter parameters
            sort: Sort options (e.g., ["rating_avg:desc"])
            page: Page number
            per_page: Results per page

        Returns:
            Search results with hits, total, facets
        """
        index = self.client.index(self.INDEX_MATERIALS)

        # Build filter string
        filter_parts = ["status = published"]
        if filters:
            if filters.get("material_type"):
                filter_parts.append(f"material_type = {filters['material_type']}")
            if filters.get("category_id"):
                filter_parts.append(f"category_ids = {filters['category_id']}")
            if filters.get("tag_id"):
                filter_parts.append(f"tag_ids = {filters['tag_id']}")
            if filters.get("language"):
                filter_parts.append(f"language = {filters['language']}")
            if filters.get("min_rating"):
                filter_parts.append(f"rating_avg >= {filters['min_rating']}")
            if filters.get("author_id"):
                filter_parts.append(f"author_id = {filters['author_id']}")

        search_params = {
            "filter": " AND ".join(filter_parts) if filter_parts else None,
            "sort": sort or ["rating_avg:desc", "views_count:desc"],
            "offset": (page - 1) * per_page,
            "limit": per_page,
            "facets": ["material_type", "language", "education_level"],
            "attributesToHighlight": ["title_ru", "description_ru"],
            "highlightPreTag": "<mark>",
            "highlightPostTag": "</mark>",
        }

        # Remove None values
        search_params = {k: v for k, v in search_params.items() if v is not None}

        result = index.search(query, search_params)

        return {
            "hits": result.get("hits", []),
            "total": result.get("estimatedTotalHits", 0),
            "facets": result.get("facetDistribution", {}),
            "processing_time_ms": result.get("processingTimeMs", 0),
        }

    async def get_suggestions(
        self,
        query: str,
        limit: int = 10,
    ) -> List[str]:
        """Get search suggestions based on query."""
        index = self.client.index(self.INDEX_MATERIALS)

        result = index.search(query, {
            "filter": "status = published",
            "limit": limit,
            "attributesToRetrieve": ["title_ru"],
        })

        return [hit["title_ru"] for hit in result.get("hits", [])]

    async def index_user(self, user_data: Dict[str, Any]) -> None:
        """Index a user for search."""
        index = self.client.index(self.INDEX_USERS)
        index.add_documents([user_data])

    async def search_users(
        self,
        query: str,
        page: int = 1,
        per_page: int = 20,
    ) -> Dict[str, Any]:
        """Search users."""
        index = self.client.index(self.INDEX_USERS)

        result = index.search(query, {
            "offset": (page - 1) * per_page,
            "limit": per_page,
        })

        return {
            "hits": result.get("hits", []),
            "total": result.get("estimatedTotalHits", 0),
        }

    async def index_collection(self, collection_data: Dict[str, Any]) -> None:
        """Index a collection for search."""
        index = self.client.index(self.INDEX_COLLECTIONS)
        index.add_documents([collection_data])

    async def rebuild_index(self, index_name: str) -> None:
        """Clear and rebuild an index."""
        index = self.client.index(index_name)
        index.delete_all_documents()
        # Documents should be re-indexed from database via Celery task
