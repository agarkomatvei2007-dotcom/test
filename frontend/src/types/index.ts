export type Locale = 'ru' | 'kk';

export type UserRole = 'user' | 'author' | 'moderator' | 'admin';

export type MaterialType = 'video' | 'document' | 'presentation' | 'other';

export type MaterialStatus = 'draft' | 'pending' | 'published' | 'rejected' | 'archived';

export type NotificationType = 'comment' | 'rating' | 'follower' | 'material_approved' | 'material_rejected' | 'mention' | 'system';

export interface User {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  avatar?: string;
  bio?: string;
  role: UserRole;
  region?: string;
  school?: string;
  position?: string;
  isVerified: boolean;
  isActive: boolean;
  googleId?: string;
  createdAt: string;
  updatedAt: string;
}

export interface UserProfile extends User {
  materialsCount: number;
  totalViews: number;
  totalDownloads: number;
  averageRating: number;
  followersCount: number;
  followingCount: number;
}

export interface AuthTokens {
  accessToken: string;
  refreshToken: string;
  tokenType: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  firstName: string;
  lastName: string;
}

export interface GoogleAuthRequest {
  credential: string;
}

export interface Category {
  id: string;
  nameRu: string;
  nameKk: string;
  slug: string;
  parentId?: string;
  order: number;
  isActive: boolean;
  children?: Category[];
  materialsCount?: number;
}

export interface Tag {
  id: string;
  name: string;
  slug: string;
  usageCount: number;
}

export interface MaterialFile {
  id: string;
  materialId: string;
  fileType: MaterialType;
  originalFilename: string;
  storagePath: string;
  fileSize: number;
  mimeType: string;
  duration?: number;
  thumbnailPath?: string;
  hlsPath?: string;
  isProcessed: boolean;
  processingError?: string;
  createdAt: string;
}

export interface Material {
  id: string;
  titleRu: string;
  titleKk?: string;
  descriptionRu?: string;
  descriptionKk?: string;
  slug: string;
  authorId: string;
  author: User;
  categoryId: string;
  category: Category;
  type: MaterialType;
  status: MaterialStatus;
  language: Locale;
  grade?: string;
  viewsCount: number;
  downloadsCount: number;
  averageRating: number;
  ratingsCount: number;
  isFeatured: boolean;
  publishedAt?: string;
  createdAt: string;
  updatedAt: string;
  tags: Tag[];
  files: MaterialFile[];
}

export interface MaterialListItem {
  id: string;
  titleRu: string;
  titleKk?: string;
  slug: string;
  author: {
    id: string;
    firstName: string;
    lastName: string;
    avatar?: string;
  };
  category: {
    id: string;
    nameRu: string;
    nameKk: string;
    slug: string;
  };
  type: MaterialType;
  thumbnailUrl?: string;
  viewsCount: number;
  averageRating: number;
  ratingsCount: number;
  publishedAt?: string;
}

export interface Rating {
  id: string;
  userId: string;
  user: User;
  materialId: string;
  score: number;
  review?: string;
  createdAt: string;
  updatedAt: string;
}

export interface Comment {
  id: string;
  userId: string;
  user: User;
  materialId: string;
  parentId?: string;
  content: string;
  isEdited: boolean;
  createdAt: string;
  updatedAt: string;
  replies?: Comment[];
  repliesCount?: number;
}

export interface Collection {
  id: string;
  userId: string;
  user?: User;
  name: string;
  description?: string;
  isPublic: boolean;
  materialsCount: number;
  createdAt: string;
  updatedAt: string;
  materials?: MaterialListItem[];
}

export interface Notification {
  id: string;
  userId: string;
  type: NotificationType;
  title: string;
  message: string;
  data?: Record<string, any>;
  isRead: boolean;
  createdAt: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export interface SearchFilters {
  query?: string;
  categoryId?: string;
  type?: MaterialType;
  grade?: string;
  language?: Locale;
  minRating?: number;
  authorId?: string;
  dateFrom?: string;
  dateTo?: string;
}

export interface SearchParams extends SearchFilters {
  page?: number;
  pageSize?: number;
  sortBy?: 'relevance' | 'newest' | 'oldest' | 'rating' | 'views' | 'downloads';
}

export interface SearchResult {
  materials: PaginatedResponse<MaterialListItem>;
  facets: {
    categories: { id: string; name: string; count: number }[];
    types: { type: MaterialType; count: number }[];
    grades: { grade: string; count: number }[];
  };
}

export interface UploadProgress {
  filename: string;
  progress: number;
  status: 'pending' | 'uploading' | 'processing' | 'completed' | 'error';
  error?: string;
}

export interface CreateMaterialRequest {
  titleRu: string;
  titleKk?: string;
  descriptionRu?: string;
  descriptionKk?: string;
  categoryId: string;
  type: MaterialType;
  language: Locale;
  grade?: string;
  tagIds?: string[];
}

export interface UpdateMaterialRequest extends Partial<CreateMaterialRequest> {
  status?: MaterialStatus;
}

export interface CreateRatingRequest {
  score: number;
  review?: string;
}

export interface CreateCommentRequest {
  content: string;
  parentId?: string;
}

export interface CreateCollectionRequest {
  name: string;
  description?: string;
  isPublic?: boolean;
}

export interface AdminStats {
  totalUsers: number;
  totalMaterials: number;
  pendingModeration: number;
  todayViews: number;
  newUsersToday: number;
  newMaterialsToday: number;
  usersGrowth: number;
  materialsGrowth: number;
}

export interface ModerationItem {
  material: Material;
  submittedAt: string;
  author: User;
}

export interface ApiError {
  detail: string;
  code?: string;
}
