'use client';

import * as React from 'react';
import { useParams } from 'next/navigation';
import { useTranslations, useLocale } from 'next-intl';
import {
  Heart,
  Share2,
  Download,
  Eye,
  Clock,
  Calendar,
  Star,
  MessageSquare,
  BookmarkPlus,
  Flag,
  ChevronRight,
} from 'lucide-react';
import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';
import { Skeleton } from '@/components/ui/skeleton';
import { VideoPlayer } from '@/components/video/VideoPlayer';
import { RatingStars } from '@/components/materials/RatingStars';
import { CommentSection } from '@/components/materials/CommentSection';
import { MaterialGrid } from '@/components/materials/MaterialGrid';
import { useToast } from '@/hooks/use-toast';
import { useAuthStore } from '@/stores/auth';
import { materialsService } from '@/services/materials';
import { formatDate, formatNumber, formatDuration, formatFileSize, getInitials } from '@/lib/utils';
import type { Material, MaterialListItem, Locale } from '@/types';

export default function MaterialPage() {
  const t = useTranslations();
  const params = useParams();
  const locale = useLocale() as Locale;
  const { toast } = useToast();
  const { isAuthenticated } = useAuthStore();

  const [material, setMaterial] = React.useState<Material | null>(null);
  const [relatedMaterials, setRelatedMaterials] = React.useState<MaterialListItem[]>([]);
  const [isFavorite, setIsFavorite] = React.useState(false);
  const [isLoading, setIsLoading] = React.useState(true);

  const slug = params.slug as string;

  // Fetch material
  React.useEffect(() => {
    const fetchMaterial = async () => {
      setIsLoading(true);
      try {
        const data = await materialsService.getBySlug(slug);
        setMaterial(data);

        // Increment view count
        materialsService.incrementView(data.id);

        // Check if favorite
        if (isAuthenticated) {
          const favorite = await materialsService.checkFavorite(data.id);
          setIsFavorite(favorite);
        }

        // Fetch related materials
        const related = await materialsService.getRelated(data.id);
        setRelatedMaterials(related);
      } catch (error) {
        console.error('Failed to fetch material:', error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchMaterial();
  }, [slug, isAuthenticated]);

  const handleFavorite = async () => {
    if (!isAuthenticated || !material) {
      toast({
        title: t('errors.unauthorized'),
        description: t('errors.unauthorizedDescription'),
        variant: 'destructive',
      });
      return;
    }

    try {
      if (isFavorite) {
        await materialsService.removeFromFavorites(material.id);
        setIsFavorite(false);
        toast({ title: t('materials.removeFromFavorites') });
      } else {
        await materialsService.addToFavorites(material.id);
        setIsFavorite(true);
        toast({ title: t('materials.addToFavorites'), variant: 'success' });
      }
    } catch (error) {
      toast({
        title: t('common.error'),
        variant: 'destructive',
      });
    }
  };

  const handleShare = async () => {
    const url = window.location.href;
    try {
      await navigator.clipboard.writeText(url);
      toast({ title: t('common.copied'), variant: 'success' });
    } catch {
      toast({ title: t('common.error'), variant: 'destructive' });
    }
  };

  const handleDownload = async () => {
    if (!material) return;
    await materialsService.incrementDownload(material.id);
    // Trigger download logic here
  };

  if (isLoading) {
    return <MaterialPageSkeleton />;
  }

  if (!material) {
    return (
      <div className="container py-12 text-center">
        <h1 className="text-2xl font-bold mb-4">{t('errors.notFound')}</h1>
        <p className="text-muted-foreground mb-6">{t('errors.notFoundDescription')}</p>
        <Button asChild>
          <Link href={`/${locale}/catalog`}>{t('errors.goBack')}</Link>
        </Button>
      </div>
    );
  }

  const title = locale === 'kk' && material.titleKk ? material.titleKk : material.titleRu;
  const description =
    locale === 'kk' && material.descriptionKk ? material.descriptionKk : material.descriptionRu;
  const categoryName = locale === 'kk' ? material.category.nameKk : material.category.nameRu;
  const videoFile = material.files.find((f) => f.fileType === 'video');

  return (
    <div className="container py-8">
      {/* Breadcrumbs */}
      <nav className="breadcrumbs mb-6">
        <Link href={`/${locale}`}>{t('nav.home')}</Link>
        <ChevronRight className="h-4 w-4 separator" />
        <Link href={`/${locale}/catalog`}>{t('nav.catalog')}</Link>
        <ChevronRight className="h-4 w-4 separator" />
        <Link href={`/${locale}/categories/${material.category.slug}`}>{categoryName}</Link>
        <ChevronRight className="h-4 w-4 separator" />
        <span className="text-foreground">{title}</span>
      </nav>

      <div className="grid lg:grid-cols-3 gap-8">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Video Player / Preview */}
          {material.type === 'video' && videoFile?.hlsPath ? (
            <VideoPlayer
              src={videoFile.hlsPath}
              poster={videoFile.thumbnailPath}
              title={title}
            />
          ) : (
            <div className="aspect-video bg-muted rounded-lg flex items-center justify-center">
              <div className="text-center">
                <Download className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <Button onClick={handleDownload}>
                  <Download className="h-4 w-4 mr-2" />
                  {t('common.download')}
                </Button>
              </div>
            </div>
          )}

          {/* Title and Actions */}
          <div>
            <div className="flex flex-wrap gap-2 mb-3">
              <Badge>{categoryName}</Badge>
              {material.grade && (
                <Badge variant="secondary">
                  {material.grade} {locale === 'kk' ? 'сынып' : 'класс'}
                </Badge>
              )}
              <Badge variant="outline">{t(`materials.${material.type}`)}</Badge>
            </div>
            <h1 className="text-2xl md:text-3xl font-bold mb-4">{title}</h1>

            {/* Stats */}
            <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground mb-4">
              <div className="flex items-center gap-1">
                <Eye className="h-4 w-4" />
                <span>{formatNumber(material.viewsCount, locale)}</span>
              </div>
              <div className="flex items-center gap-1">
                <Download className="h-4 w-4" />
                <span>{formatNumber(material.downloadsCount, locale)}</span>
              </div>
              {material.ratingsCount > 0 && (
                <div className="flex items-center gap-1">
                  <Star className="h-4 w-4 fill-accent text-accent" />
                  <span>
                    {material.averageRating.toFixed(1)} ({material.ratingsCount})
                  </span>
                </div>
              )}
              {videoFile?.duration && (
                <div className="flex items-center gap-1">
                  <Clock className="h-4 w-4" />
                  <span>{formatDuration(videoFile.duration)}</span>
                </div>
              )}
              <div className="flex items-center gap-1">
                <Calendar className="h-4 w-4" />
                <span>{formatDate(material.publishedAt || material.createdAt, locale)}</span>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex flex-wrap gap-2">
              <Button
                variant={isFavorite ? 'default' : 'outline'}
                onClick={handleFavorite}
              >
                <Heart className={`h-4 w-4 mr-2 ${isFavorite ? 'fill-current' : ''}`} />
                {isFavorite ? t('materials.removeFromFavorites') : t('materials.addToFavorites')}
              </Button>
              <Button variant="outline" onClick={handleShare}>
                <Share2 className="h-4 w-4 mr-2" />
                {t('common.share')}
              </Button>
              <Button variant="outline">
                <BookmarkPlus className="h-4 w-4 mr-2" />
                {t('materials.addToCollection')}
              </Button>
              <Button variant="ghost" size="icon">
                <Flag className="h-4 w-4" />
              </Button>
            </div>
          </div>

          <Separator />

          {/* Description */}
          {description && (
            <div>
              <h2 className="text-lg font-semibold mb-3">{t('materials.description')}</h2>
              <div className="prose prose-sm max-w-none text-muted-foreground">
                {description}
              </div>
            </div>
          )}

          {/* Tags */}
          {material.tags.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {material.tags.map((tag) => (
                <Link
                  key={tag.id}
                  href={`/${locale}/catalog?tag=${tag.slug}`}
                  className="tag-chip hover:bg-primary hover:text-primary-foreground"
                >
                  #{tag.name}
                </Link>
              ))}
            </div>
          )}

          <Separator />

          {/* Rating Section */}
          <RatingStars
            materialId={material.id}
            averageRating={material.averageRating}
            ratingsCount={material.ratingsCount}
          />

          <Separator />

          {/* Comments Section */}
          <CommentSection materialId={material.id} />
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Author Card */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">{t('materials.byAuthor')}</CardTitle>
            </CardHeader>
            <CardContent>
              <Link
                href={`/${locale}/users/${material.author.id}`}
                className="flex items-center gap-3 hover:bg-muted rounded-lg p-2 -m-2 transition-colors"
              >
                <Avatar className="h-12 w-12">
                  <AvatarImage src={material.author.avatar} />
                  <AvatarFallback>
                    {getInitials(material.author.firstName, material.author.lastName)}
                  </AvatarFallback>
                </Avatar>
                <div>
                  <p className="font-medium">
                    {material.author.firstName} {material.author.lastName}
                  </p>
                  <p className="text-sm text-muted-foreground">
                    {locale === 'kk' ? 'Автор' : 'Автор'}
                  </p>
                </div>
              </Link>
            </CardContent>
          </Card>

          {/* Files Card */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                {locale === 'kk' ? 'Файлдар' : 'Файлы'}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {material.files.map((file) => (
                <div
                  key={file.id}
                  className="flex items-center justify-between p-2 rounded-lg border"
                >
                  <div className="truncate pr-2">
                    <p className="text-sm font-medium truncate">{file.originalFilename}</p>
                    <p className="text-xs text-muted-foreground">
                      {formatFileSize(file.fileSize)}
                    </p>
                  </div>
                  <Button size="sm" variant="outline" onClick={handleDownload}>
                    <Download className="h-4 w-4" />
                  </Button>
                </div>
              ))}
            </CardContent>
          </Card>

          {/* Related Materials */}
          {relatedMaterials.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">{t('materials.relatedMaterials')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {relatedMaterials.slice(0, 4).map((m) => (
                  <Link
                    key={m.id}
                    href={`/${locale}/materials/${m.slug}`}
                    className="block hover:bg-muted rounded-lg p-2 -mx-2 transition-colors"
                  >
                    <p className="font-medium text-sm line-clamp-2">
                      {locale === 'kk' && m.titleKk ? m.titleKk : m.titleRu}
                    </p>
                    <div className="flex items-center gap-2 mt-1 text-xs text-muted-foreground">
                      <span>{m.author.firstName} {m.author.lastName}</span>
                      <span>•</span>
                      <div className="flex items-center gap-1">
                        <Star className="h-3 w-3 fill-accent text-accent" />
                        {m.averageRating.toFixed(1)}
                      </div>
                    </div>
                  </Link>
                ))}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}

function MaterialPageSkeleton() {
  return (
    <div className="container py-8">
      <Skeleton className="h-4 w-64 mb-6" />
      <div className="grid lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 space-y-6">
          <Skeleton className="aspect-video rounded-lg" />
          <div>
            <div className="flex gap-2 mb-3">
              <Skeleton className="h-6 w-20" />
              <Skeleton className="h-6 w-16" />
            </div>
            <Skeleton className="h-8 w-3/4 mb-4" />
            <Skeleton className="h-4 w-48 mb-4" />
            <div className="flex gap-2">
              <Skeleton className="h-10 w-32" />
              <Skeleton className="h-10 w-28" />
            </div>
          </div>
          <Skeleton className="h-px w-full" />
          <div>
            <Skeleton className="h-6 w-24 mb-3" />
            <Skeleton className="h-20 w-full" />
          </div>
        </div>
        <div className="space-y-6">
          <Skeleton className="h-40 rounded-lg" />
          <Skeleton className="h-48 rounded-lg" />
        </div>
      </div>
    </div>
  );
}
