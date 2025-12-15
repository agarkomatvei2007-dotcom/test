'use client';

import Link from 'next/link';
import Image from 'next/image';
import { useLocale } from 'next-intl';
import { Play, FileText, Presentation, File, Star, Eye, Clock } from 'lucide-react';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { cn, formatNumber, formatDuration, getInitials } from '@/lib/utils';
import type { MaterialListItem, MaterialType, Locale } from '@/types';

interface MaterialCardProps {
  material: MaterialListItem;
  className?: string;
}

const typeIcons: Record<MaterialType, React.ElementType> = {
  video: Play,
  document: FileText,
  presentation: Presentation,
  other: File,
};

const typeColors: Record<MaterialType, string> = {
  video: 'bg-red-500',
  document: 'bg-blue-500',
  presentation: 'bg-orange-500',
  other: 'bg-gray-500',
};

export function MaterialCard({ material, className }: MaterialCardProps) {
  const locale = useLocale() as Locale;
  const Icon = typeIcons[material.type];
  const title = locale === 'kk' && material.titleKk ? material.titleKk : material.titleRu;
  const categoryName = locale === 'kk' ? material.category.nameKk : material.category.nameRu;

  return (
    <Link href={`/${locale}/materials/${material.slug}`}>
      <Card className={cn('material-card h-full', className)}>
        {/* Thumbnail */}
        <div className="thumbnail relative">
          {material.thumbnailUrl ? (
            <Image
              src={material.thumbnailUrl}
              alt={title}
              fill
              className="object-cover"
            />
          ) : (
            <div className="aspect-video flex items-center justify-center bg-muted">
              <Icon className="h-12 w-12 text-muted-foreground/30" />
            </div>
          )}
          {/* Type badge */}
          <div className={cn('absolute top-2 left-2 rounded-full p-1.5', typeColors[material.type])}>
            <Icon className="h-3 w-3 text-white" />
          </div>
          {/* Play button for videos */}
          {material.type === 'video' && (
            <div className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
              <div className="bg-primary/90 rounded-full p-4">
                <Play className="h-6 w-6 text-white fill-white" />
              </div>
            </div>
          )}
        </div>

        <CardHeader className="pb-2 pt-4">
          {/* Category */}
          <Badge variant="secondary" className="w-fit mb-2">
            {categoryName}
          </Badge>
          {/* Title */}
          <h3 className="font-semibold line-clamp-2 text-base leading-snug">
            {title}
          </h3>
        </CardHeader>

        <CardContent className="pt-0">
          {/* Author */}
          <div className="flex items-center gap-2 mb-3">
            <Avatar className="h-6 w-6">
              <AvatarImage src={material.author.avatar} />
              <AvatarFallback className="text-xs">
                {getInitials(material.author.firstName, material.author.lastName)}
              </AvatarFallback>
            </Avatar>
            <span className="text-sm text-muted-foreground truncate">
              {material.author.firstName} {material.author.lastName}
            </span>
          </div>

          {/* Stats */}
          <div className="flex items-center justify-between text-sm text-muted-foreground">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-1">
                <Eye className="h-4 w-4" />
                <span>{formatNumber(material.viewsCount, locale)}</span>
              </div>
              {material.ratingsCount > 0 && (
                <div className="flex items-center gap-1">
                  <Star className="h-4 w-4 fill-accent text-accent" />
                  <span>{material.averageRating.toFixed(1)}</span>
                </div>
              )}
            </div>
            {material.publishedAt && (
              <span className="text-xs">
                {new Date(material.publishedAt).toLocaleDateString(
                  locale === 'kk' ? 'kk-KZ' : 'ru-RU',
                  { day: 'numeric', month: 'short' }
                )}
              </span>
            )}
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}
