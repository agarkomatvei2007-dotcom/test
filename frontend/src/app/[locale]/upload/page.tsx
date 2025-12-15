'use client';

import * as React from 'react';
import { useRouter, useParams } from 'next/navigation';
import { useTranslations, useLocale } from 'next-intl';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import {
  Upload,
  X,
  FileVideo,
  FileText,
  Presentation,
  File,
  Loader2,
  CheckCircle,
  AlertCircle,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useToast } from '@/hooks/use-toast';
import { useAuthStore } from '@/stores/auth';
import { api } from '@/services/api';
import { cn, formatFileSize, isVideoFile, isDocumentFile, isPresentationFile } from '@/lib/utils';
import type { Locale, MaterialType, Category } from '@/types';

const uploadSchema = z.object({
  titleRu: z.string().min(5, 'Минимум 5 символов'),
  titleKk: z.string().optional(),
  descriptionRu: z.string().min(20, 'Минимум 20 символов'),
  descriptionKk: z.string().optional(),
  categoryId: z.string().min(1, 'Выберите категорию'),
  grade: z.string().optional(),
  tags: z.string().optional(),
});

type UploadForm = z.infer<typeof uploadSchema>;

const grades = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12'];

export default function UploadPage() {
  const t = useTranslations();
  const locale = useLocale() as Locale;
  const router = useRouter();
  const { toast } = useToast();
  const { isAuthenticated } = useAuthStore();

  const [categories, setCategories] = React.useState<Category[]>([]);
  const [files, setFiles] = React.useState<File[]>([]);
  const [uploadProgress, setUploadProgress] = React.useState<Record<string, number>>({});
  const [uploadStatus, setUploadStatus] = React.useState<Record<string, 'uploading' | 'done' | 'error'>>({});
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [isDragging, setIsDragging] = React.useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
    watch,
  } = useForm<UploadForm>({
    resolver: zodResolver(uploadSchema),
  });

  // Redirect if not authenticated
  React.useEffect(() => {
    if (!isAuthenticated) {
      router.push(`/${locale}/login`);
    }
  }, [isAuthenticated, router, locale]);

  // Fetch categories
  React.useEffect(() => {
    const fetchCategories = async () => {
      try {
        const data = await api.get<{ items: Category[] }>('/categories');
        setCategories(data.items);
      } catch (error) {
        console.error('Failed to fetch categories:', error);
      }
    };
    fetchCategories();
  }, []);

  const getFileType = (file: File): MaterialType => {
    if (isVideoFile(file.name)) return 'video';
    if (isDocumentFile(file.name)) return 'document';
    if (isPresentationFile(file.name)) return 'presentation';
    return 'other';
  };

  const getFileIcon = (file: File) => {
    const type = getFileType(file);
    switch (type) {
      case 'video':
        return FileVideo;
      case 'document':
        return FileText;
      case 'presentation':
        return Presentation;
      default:
        return File;
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const droppedFiles = Array.from(e.dataTransfer.files);
    addFiles(droppedFiles);
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFiles = Array.from(e.target.files || []);
    addFiles(selectedFiles);
  };

  const addFiles = (newFiles: File[]) => {
    const validFiles = newFiles.filter((file) => {
      // Check file size (max 500MB for video, 50MB for others)
      const maxSize = isVideoFile(file.name) ? 500 * 1024 * 1024 : 50 * 1024 * 1024;
      if (file.size > maxSize) {
        toast({
          title: `Файл ${file.name} слишком большой`,
          variant: 'destructive',
        });
        return false;
      }
      return true;
    });
    setFiles((prev) => [...prev, ...validFiles]);
  };

  const removeFile = (index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const uploadFile = async (file: File, materialId: string): Promise<void> => {
    const formData = new FormData();
    formData.append('file', file);

    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();

      xhr.upload.addEventListener('progress', (event) => {
        if (event.lengthComputable) {
          const progress = Math.round((event.loaded / event.total) * 100);
          setUploadProgress((prev) => ({ ...prev, [file.name]: progress }));
        }
      });

      xhr.addEventListener('load', () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          setUploadStatus((prev) => ({ ...prev, [file.name]: 'done' }));
          resolve();
        } else {
          setUploadStatus((prev) => ({ ...prev, [file.name]: 'error' }));
          reject(new Error(xhr.statusText));
        }
      });

      xhr.addEventListener('error', () => {
        setUploadStatus((prev) => ({ ...prev, [file.name]: 'error' }));
        reject(new Error('Upload failed'));
      });

      xhr.open('POST', `/api/v1/upload/material/${materialId}`);
      xhr.setRequestHeader('Authorization', `Bearer ${useAuthStore.getState().tokens?.accessToken}`);
      xhr.send(formData);

      setUploadStatus((prev) => ({ ...prev, [file.name]: 'uploading' }));
    });
  };

  const onSubmit = async (data: UploadForm) => {
    if (files.length === 0) {
      toast({
        title: locale === 'kk' ? 'Файл таңдаңыз' : 'Выберите файл',
        variant: 'destructive',
      });
      return;
    }

    setIsSubmitting(true);

    try {
      // Create material
      const material = await api.post<{ id: string }>('/materials', {
        title_ru: data.titleRu,
        title_kk: data.titleKk || null,
        description_ru: data.descriptionRu,
        description_kk: data.descriptionKk || null,
        category_id: data.categoryId,
        type: getFileType(files[0]),
        language: locale,
        grade: data.grade || null,
        tags: data.tags ? data.tags.split(',').map((t) => t.trim()) : [],
      });

      // Upload files
      for (const file of files) {
        await uploadFile(file, material.id);
      }

      toast({
        title: t('materials.uploadSuccess'),
        variant: 'success',
      });

      router.push(`/${locale}/my-materials`);
    } catch (error) {
      toast({
        title: t('materials.uploadError'),
        description: error instanceof Error ? error.message : 'Upload failed',
        variant: 'destructive',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="container py-8 max-w-3xl">
      <h1 className="text-3xl font-bold mb-2">{t('materials.uploadMaterial')}</h1>
      <p className="text-muted-foreground mb-8">
        {locale === 'kk'
          ? 'Әдістемелік материалды жүктеңіз және қауымдастықпен бөлісіңіз'
          : 'Загрузите методический материал и поделитесь с сообществом'}
      </p>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* File Upload */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">
              {locale === 'kk' ? 'Файлдар' : 'Файлы'}
            </CardTitle>
            <CardDescription>{t('materials.dragAndDrop')}</CardDescription>
          </CardHeader>
          <CardContent>
            <div
              className={cn(
                'dropzone',
                isDragging && 'active',
                files.length > 0 && 'border-solid'
              )}
              onDragOver={(e) => {
                e.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={handleDrop}
            >
              {files.length === 0 ? (
                <label className="cursor-pointer">
                  <Upload className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
                  <p className="text-sm text-muted-foreground mb-2">
                    {t('materials.dragAndDrop')}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {t('materials.maxFileSize', { size: '500 МБ' })}
                  </p>
                  <input
                    type="file"
                    className="hidden"
                    multiple
                    accept=".mp4,.mov,.avi,.webm,.pdf,.doc,.docx,.ppt,.pptx"
                    onChange={handleFileSelect}
                  />
                </label>
              ) : (
                <div className="space-y-2 text-left">
                  {files.map((file, index) => {
                    const Icon = getFileIcon(file);
                    const status = uploadStatus[file.name];
                    const progress = uploadProgress[file.name] || 0;

                    return (
                      <div
                        key={index}
                        className="flex items-center gap-3 p-3 rounded-lg border bg-background"
                      >
                        <Icon className="h-8 w-8 text-primary flex-shrink-0" />
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium truncate">{file.name}</p>
                          <p className="text-xs text-muted-foreground">
                            {formatFileSize(file.size)}
                          </p>
                          {status === 'uploading' && (
                            <div className="mt-1 h-1.5 bg-muted rounded-full overflow-hidden">
                              <div
                                className="h-full bg-primary transition-all"
                                style={{ width: `${progress}%` }}
                              />
                            </div>
                          )}
                        </div>
                        {status === 'done' && (
                          <CheckCircle className="h-5 w-5 text-green-500 flex-shrink-0" />
                        )}
                        {status === 'error' && (
                          <AlertCircle className="h-5 w-5 text-destructive flex-shrink-0" />
                        )}
                        {!status && (
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            onClick={() => removeFile(index)}
                          >
                            <X className="h-4 w-4" />
                          </Button>
                        )}
                      </div>
                    );
                  })}
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    className="mt-2"
                    onClick={() => document.getElementById('file-input')?.click()}
                  >
                    <Upload className="h-4 w-4 mr-2" />
                    {locale === 'kk' ? 'Тағы қосу' : 'Добавить ещё'}
                  </Button>
                  <input
                    id="file-input"
                    type="file"
                    className="hidden"
                    multiple
                    accept=".mp4,.mov,.avi,.webm,.pdf,.doc,.docx,.ppt,.pptx"
                    onChange={handleFileSelect}
                  />
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Material Info */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">
              {locale === 'kk' ? 'Материал туралы' : 'О материале'}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Title */}
            <div className="space-y-2">
              <Label htmlFor="titleRu">{t('materials.materialTitle')} *</Label>
              <Input
                id="titleRu"
                {...register('titleRu')}
                error={!!errors.titleRu}
                placeholder={locale === 'kk' ? 'Орысша атауы' : 'Название на русском'}
              />
              {errors.titleRu && (
                <p className="text-sm text-destructive">{errors.titleRu.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="titleKk">{t('materials.materialTitleKk')}</Label>
              <Input
                id="titleKk"
                {...register('titleKk')}
                placeholder={locale === 'kk' ? 'Қазақша атауы' : 'Название на казахском'}
              />
            </div>

            {/* Description */}
            <div className="space-y-2">
              <Label htmlFor="descriptionRu">{t('materials.description')} *</Label>
              <Textarea
                id="descriptionRu"
                {...register('descriptionRu')}
                error={!!errors.descriptionRu}
                rows={4}
                placeholder={
                  locale === 'kk'
                    ? 'Материалдың мазмұнын сипаттаңыз...'
                    : 'Опишите содержание материала...'
                }
              />
              {errors.descriptionRu && (
                <p className="text-sm text-destructive">{errors.descriptionRu.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="descriptionKk">{t('materials.descriptionKk')}</Label>
              <Textarea
                id="descriptionKk"
                {...register('descriptionKk')}
                rows={4}
                placeholder={
                  locale === 'kk'
                    ? 'Қазақша сипаттама...'
                    : 'Описание на казахском...'
                }
              />
            </div>

            {/* Category */}
            <div className="space-y-2">
              <Label htmlFor="categoryId">{t('materials.category')} *</Label>
              <select
                id="categoryId"
                {...register('categoryId')}
                className={cn(
                  'flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2',
                  errors.categoryId && 'border-destructive'
                )}
              >
                <option value="">
                  {locale === 'kk' ? 'Санатты таңдаңыз' : 'Выберите категорию'}
                </option>
                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {locale === 'kk' ? category.nameKk : category.nameRu}
                  </option>
                ))}
              </select>
              {errors.categoryId && (
                <p className="text-sm text-destructive">{errors.categoryId.message}</p>
              )}
            </div>

            {/* Grade */}
            <div className="space-y-2">
              <Label htmlFor="grade">{t('materials.grade')}</Label>
              <select
                id="grade"
                {...register('grade')}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                <option value="">
                  {locale === 'kk' ? 'Сыныпты таңдаңыз' : 'Выберите класс'}
                </option>
                {grades.map((grade) => (
                  <option key={grade} value={grade}>
                    {grade} {locale === 'kk' ? 'сынып' : 'класс'}
                  </option>
                ))}
              </select>
            </div>

            {/* Tags */}
            <div className="space-y-2">
              <Label htmlFor="tags">{t('materials.tags')}</Label>
              <Input
                id="tags"
                {...register('tags')}
                placeholder={
                  locale === 'kk'
                    ? 'Тегтер, үтірмен бөлінген'
                    : 'Теги через запятую'
                }
              />
              <p className="text-xs text-muted-foreground">
                {locale === 'kk'
                  ? 'Мысалы: математика, 5 сынып, теңдеулер'
                  : 'Например: математика, 5 класс, уравнения'}
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Submit */}
        <div className="flex justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => router.back()}>
            {t('common.cancel')}
          </Button>
          <Button type="submit" disabled={isSubmitting || files.length === 0}>
            {isSubmitting && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
            <Upload className="h-4 w-4 mr-2" />
            {t('common.upload')}
          </Button>
        </div>
      </form>
    </div>
  );
}
