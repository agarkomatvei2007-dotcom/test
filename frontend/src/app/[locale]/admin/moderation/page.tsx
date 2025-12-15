'use client';

import * as React from 'react';
import { useTranslations, useLocale } from 'next-intl';
import Link from 'next/link';
import {
  Check,
  X,
  Eye,
  FileText,
  Video,
  Presentation,
  Loader2,
  AlertTriangle,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Textarea } from '@/components/ui/textarea';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { useToast } from '@/hooks/use-toast';
import { api } from '@/services/api';
import { formatRelativeTime, formatFileSize, getInitials } from '@/lib/utils';
import type { Locale, Material, MaterialType } from '@/types';

const typeIcons: Record<MaterialType, React.ElementType> = {
  video: Video,
  document: FileText,
  presentation: Presentation,
  other: FileText,
};

export default function ModerationPage() {
  const t = useTranslations();
  const locale = useLocale() as Locale;
  const { toast } = useToast();

  const [materials, setMaterials] = React.useState<Material[]>([]);
  const [isLoading, setIsLoading] = React.useState(true);
  const [selectedMaterial, setSelectedMaterial] = React.useState<Material | null>(null);
  const [rejectDialogOpen, setRejectDialogOpen] = React.useState(false);
  const [rejectReason, setRejectReason] = React.useState('');
  const [isProcessing, setIsProcessing] = React.useState(false);

  React.useEffect(() => {
    fetchMaterials();
  }, []);

  const fetchMaterials = async () => {
    try {
      const data = await api.get<{ items: Material[] }>('/materials/moderation/pending');
      setMaterials(data.items);
    } catch (error) {
      console.error('Failed to fetch materials:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleApprove = async (material: Material) => {
    setIsProcessing(true);
    try {
      await api.post(`/materials/${material.id}/approve`);
      setMaterials((prev) => prev.filter((m) => m.id !== material.id));
      toast({
        title: locale === 'kk' ? 'Материал қабылданды' : 'Материал одобрен',
        variant: 'success',
      });
    } catch (error) {
      toast({
        title: t('common.error'),
        variant: 'destructive',
      });
    } finally {
      setIsProcessing(false);
    }
  };

  const handleReject = async () => {
    if (!selectedMaterial || !rejectReason.trim()) return;

    setIsProcessing(true);
    try {
      await api.post(`/materials/${selectedMaterial.id}/reject`, {
        reason: rejectReason,
      });
      setMaterials((prev) => prev.filter((m) => m.id !== selectedMaterial.id));
      setRejectDialogOpen(false);
      setSelectedMaterial(null);
      setRejectReason('');
      toast({
        title: locale === 'kk' ? 'Материал қабылданбады' : 'Материал отклонён',
        variant: 'success',
      });
    } catch (error) {
      toast({
        title: t('common.error'),
        variant: 'destructive',
      });
    } finally {
      setIsProcessing(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">{t('admin.moderation')}</h1>
        <p className="text-muted-foreground">
          {locale === 'kk'
            ? 'Жарияланғанға дейін материалдарды тексеріңіз'
            : 'Проверьте материалы перед публикацией'}
        </p>
      </div>

      {materials.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <Check className="h-12 w-12 mx-auto text-green-500 mb-4" />
            <h3 className="text-lg font-medium mb-2">{t('admin.noItemsToModerate')}</h3>
            <p className="text-sm text-muted-foreground">
              {locale === 'kk'
                ? 'Барлық материалдар тексерілген'
                : 'Все материалы проверены'}
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {materials.map((material) => {
            const Icon = typeIcons[material.type];
            const title =
              locale === 'kk' && material.titleKk ? material.titleKk : material.titleRu;
            const description =
              locale === 'kk' && material.descriptionKk
                ? material.descriptionKk
                : material.descriptionRu;

            return (
              <Card key={material.id}>
                <CardHeader>
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex items-start gap-4 min-w-0">
                      <div className="p-3 rounded-lg bg-primary/10">
                        <Icon className="h-6 w-6 text-primary" />
                      </div>
                      <div className="min-w-0">
                        <CardTitle className="text-lg">{title}</CardTitle>
                        <CardDescription className="line-clamp-2 mt-1">
                          {description}
                        </CardDescription>
                      </div>
                    </div>
                    <Badge>{t(`materials.${material.type}`)}</Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground mb-4">
                    {/* Author */}
                    <div className="flex items-center gap-2">
                      <Avatar className="h-6 w-6">
                        <AvatarImage src={material.author.avatar} />
                        <AvatarFallback className="text-xs">
                          {getInitials(material.author.firstName, material.author.lastName)}
                        </AvatarFallback>
                      </Avatar>
                      <span>
                        {material.author.firstName} {material.author.lastName}
                      </span>
                    </div>

                    {/* Category */}
                    <Badge variant="outline">
                      {locale === 'kk'
                        ? material.category.nameKk
                        : material.category.nameRu}
                    </Badge>

                    {/* Grade */}
                    {material.grade && (
                      <span>
                        {material.grade} {locale === 'kk' ? 'сынып' : 'класс'}
                      </span>
                    )}

                    {/* Date */}
                    <span>{formatRelativeTime(material.createdAt, locale)}</span>

                    {/* Files info */}
                    {material.files.length > 0 && (
                      <span>
                        {material.files.length}{' '}
                        {locale === 'kk' ? 'файл' : 'файл(ов)'}
                        {' • '}
                        {formatFileSize(
                          material.files.reduce((sum, f) => sum + f.fileSize, 0)
                        )}
                      </span>
                    )}
                  </div>

                  {/* Tags */}
                  {material.tags.length > 0 && (
                    <div className="flex flex-wrap gap-2 mb-4">
                      {material.tags.map((tag) => (
                        <Badge key={tag.id} variant="secondary" className="text-xs">
                          #{tag.name}
                        </Badge>
                      ))}
                    </div>
                  )}

                  {/* Actions */}
                  <div className="flex items-center gap-2">
                    <Button
                      onClick={() => handleApprove(material)}
                      disabled={isProcessing}
                      className="gap-2"
                    >
                      <Check className="h-4 w-4" />
                      {t('admin.approve')}
                    </Button>
                    <Button
                      variant="destructive"
                      onClick={() => {
                        setSelectedMaterial(material);
                        setRejectDialogOpen(true);
                      }}
                      disabled={isProcessing}
                      className="gap-2"
                    >
                      <X className="h-4 w-4" />
                      {t('admin.reject')}
                    </Button>
                    <Button asChild variant="outline" className="gap-2">
                      <Link
                        href={`/${locale}/materials/${material.slug}`}
                        target="_blank"
                      >
                        <Eye className="h-4 w-4" />
                        {t('common.view')}
                      </Link>
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Reject Dialog */}
      <Dialog open={rejectDialogOpen} onOpenChange={setRejectDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-destructive" />
              {t('admin.reject')}
            </DialogTitle>
            <DialogDescription>
              {locale === 'kk'
                ? 'Материалды неге қабылдамайтыныңызды түсіндіріңіз'
                : 'Объясните, почему вы отклоняете материал'}
            </DialogDescription>
          </DialogHeader>
          <Textarea
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
            placeholder={
              locale === 'kk'
                ? 'Қабылдамау себебі...'
                : 'Причина отклонения...'
            }
            rows={4}
          />
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setRejectDialogOpen(false);
                setSelectedMaterial(null);
                setRejectReason('');
              }}
            >
              {t('common.cancel')}
            </Button>
            <Button
              variant="destructive"
              onClick={handleReject}
              disabled={isProcessing || !rejectReason.trim()}
            >
              {isProcessing && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              {t('admin.reject')}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
