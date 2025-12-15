import { api } from './api';
import type {
  Material,
  MaterialListItem,
  PaginatedResponse,
  SearchParams,
  SearchResult,
  CreateMaterialRequest,
  UpdateMaterialRequest,
} from '@/types';

export const materialsService = {
  async getAll(params?: SearchParams): Promise<PaginatedResponse<MaterialListItem>> {
    return api.get('/materials', { params: params as any });
  },

  async getById(id: string): Promise<Material> {
    return api.get(`/materials/${id}`);
  },

  async getBySlug(slug: string): Promise<Material> {
    return api.get(`/materials/slug/${slug}`);
  },

  async create(data: CreateMaterialRequest): Promise<Material> {
    return api.post('/materials', {
      title_ru: data.titleRu,
      title_kk: data.titleKk,
      description_ru: data.descriptionRu,
      description_kk: data.descriptionKk,
      category_id: data.categoryId,
      type: data.type,
      language: data.language,
      grade: data.grade,
      tag_ids: data.tagIds,
    });
  },

  async update(id: string, data: UpdateMaterialRequest): Promise<Material> {
    const payload: Record<string, any> = {};
    if (data.titleRu !== undefined) payload.title_ru = data.titleRu;
    if (data.titleKk !== undefined) payload.title_kk = data.titleKk;
    if (data.descriptionRu !== undefined) payload.description_ru = data.descriptionRu;
    if (data.descriptionKk !== undefined) payload.description_kk = data.descriptionKk;
    if (data.categoryId !== undefined) payload.category_id = data.categoryId;
    if (data.type !== undefined) payload.type = data.type;
    if (data.language !== undefined) payload.language = data.language;
    if (data.grade !== undefined) payload.grade = data.grade;
    if (data.tagIds !== undefined) payload.tag_ids = data.tagIds;
    if (data.status !== undefined) payload.status = data.status;

    return api.patch(`/materials/${id}`, payload);
  },

  async delete(id: string): Promise<void> {
    return api.delete(`/materials/${id}`);
  },

  async search(params: SearchParams): Promise<SearchResult> {
    return api.get('/search', {
      params: {
        q: params.query,
        category_id: params.categoryId,
        type: params.type,
        grade: params.grade,
        language: params.language,
        min_rating: params.minRating,
        author_id: params.authorId,
        date_from: params.dateFrom,
        date_to: params.dateTo,
        page: params.page,
        page_size: params.pageSize,
        sort_by: params.sortBy,
      },
    });
  },

  async getPopular(limit: number = 10): Promise<MaterialListItem[]> {
    const result = await api.get<PaginatedResponse<MaterialListItem>>('/materials', {
      params: { sort_by: 'views', page_size: limit },
    });
    return result.items;
  },

  async getRecent(limit: number = 10): Promise<MaterialListItem[]> {
    const result = await api.get<PaginatedResponse<MaterialListItem>>('/materials', {
      params: { sort_by: 'newest', page_size: limit },
    });
    return result.items;
  },

  async getByCategory(categoryId: string, params?: SearchParams): Promise<PaginatedResponse<MaterialListItem>> {
    return api.get('/materials', {
      params: { ...params, category_id: categoryId } as any,
    });
  },

  async getByAuthor(authorId: string, params?: SearchParams): Promise<PaginatedResponse<MaterialListItem>> {
    return api.get('/materials', {
      params: { ...params, author_id: authorId } as any,
    });
  },

  async getFavorites(params?: { page?: number; pageSize?: number }): Promise<PaginatedResponse<MaterialListItem>> {
    return api.get('/materials/favorites', { params: params as any });
  },

  async addToFavorites(materialId: string): Promise<void> {
    return api.post(`/materials/${materialId}/favorite`);
  },

  async removeFromFavorites(materialId: string): Promise<void> {
    return api.delete(`/materials/${materialId}/favorite`);
  },

  async checkFavorite(materialId: string): Promise<boolean> {
    try {
      await api.get(`/materials/${materialId}/favorite`);
      return true;
    } catch {
      return false;
    }
  },

  async incrementView(materialId: string): Promise<void> {
    return api.post(`/materials/${materialId}/view`);
  },

  async incrementDownload(materialId: string): Promise<void> {
    return api.post(`/materials/${materialId}/download`);
  },

  async getRelated(materialId: string, limit: number = 5): Promise<MaterialListItem[]> {
    return api.get(`/materials/${materialId}/related`, {
      params: { limit },
    });
  },

  async submitForModeration(materialId: string): Promise<void> {
    return api.post(`/materials/${materialId}/submit`);
  },

  async approve(materialId: string): Promise<void> {
    return api.post(`/materials/${materialId}/approve`);
  },

  async reject(materialId: string, reason: string): Promise<void> {
    return api.post(`/materials/${materialId}/reject`, { reason });
  },

  async getPendingModeration(params?: { page?: number; pageSize?: number }): Promise<PaginatedResponse<Material>> {
    return api.get('/materials/moderation/pending', { params: params as any });
  },
};
