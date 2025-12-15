'use client';

import * as React from 'react';
import { useTranslations, useLocale } from 'next-intl';
import { Star, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useToast } from '@/hooks/use-toast';
import { useAuthStore } from '@/stores/auth';
import { api } from '@/services/api';
import { cn } from '@/lib/utils';
import type { Rating, Locale } from '@/types';

interface RatingStarsProps {
  materialId: string;
  averageRating: number;
  ratingsCount: number;
}

export function RatingStars({ materialId, averageRating, ratingsCount }: RatingStarsProps) {
  const t = useTranslations();
  const locale = useLocale() as Locale;
  const { toast } = useToast();
  const { isAuthenticated } = useAuthStore();

  const [userRating, setUserRating] = React.useState<Rating | null>(null);
  const [hoverRating, setHoverRating] = React.useState(0);
  const [selectedRating, setSelectedRating] = React.useState(0);
  const [review, setReview] = React.useState('');
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [showReviewForm, setShowReviewForm] = React.useState(false);

  // Fetch user's existing rating
  React.useEffect(() => {
    if (isAuthenticated) {
      const fetchUserRating = async () => {
        try {
          const ratings = await api.get<{ items: Rating[] }>(`/ratings/material/${materialId}/my`);
          if (ratings.items.length > 0) {
            const rating = ratings.items[0];
            setUserRating(rating);
            setSelectedRating(rating.score);
            setReview(rating.review || '');
          }
        } catch {
          // No rating yet
        }
      };
      fetchUserRating();
    }
  }, [materialId, isAuthenticated]);

  const handleSubmitRating = async () => {
    if (!isAuthenticated) {
      toast({
        title: t('errors.unauthorized'),
        description: t('errors.unauthorizedDescription'),
        variant: 'destructive',
      });
      return;
    }

    if (selectedRating === 0) {
      toast({
        title: t('ratings.rate'),
        variant: 'destructive',
      });
      return;
    }

    setIsSubmitting(true);
    try {
      if (userRating) {
        // Update existing rating
        await api.put(`/ratings/${userRating.id}`, {
          score: selectedRating,
          review: review || undefined,
        });
      } else {
        // Create new rating
        await api.post(`/ratings/material/${materialId}`, {
          score: selectedRating,
          review: review || undefined,
        });
      }
      toast({
        title: t('ratings.reviewSuccess'),
        variant: 'success',
      });
      setShowReviewForm(false);
    } catch (error) {
      toast({
        title: t('common.error'),
        variant: 'destructive',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const starLabels = {
    1: t('ratings.stars.1'),
    2: t('ratings.stars.2'),
    3: t('ratings.stars.3'),
    4: t('ratings.stars.4'),
    5: t('ratings.stars.5'),
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{t('ratings.title')}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Average Rating Display */}
        <div className="flex items-center gap-4">
          <div className="text-4xl font-bold">{averageRating.toFixed(1)}</div>
          <div>
            <div className="flex gap-0.5 mb-1">
              {[1, 2, 3, 4, 5].map((star) => (
                <Star
                  key={star}
                  className={cn(
                    'h-5 w-5',
                    star <= Math.round(averageRating)
                      ? 'fill-accent text-accent'
                      : 'text-muted-foreground/30'
                  )}
                />
              ))}
            </div>
            <p className="text-sm text-muted-foreground">
              {t('ratings.totalRatings', { count: ratingsCount })}
            </p>
          </div>
        </div>

        {/* User Rating */}
        {isAuthenticated && (
          <>
            <div className="border-t pt-4">
              <p className="text-sm font-medium mb-2">{t('ratings.yourRating')}</p>
              <div className="flex items-center gap-2">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    className="p-1 transition-transform hover:scale-110"
                    onMouseEnter={() => setHoverRating(star)}
                    onMouseLeave={() => setHoverRating(0)}
                    onClick={() => {
                      setSelectedRating(star);
                      setShowReviewForm(true);
                    }}
                  >
                    <Star
                      className={cn(
                        'h-8 w-8 transition-colors',
                        star <= (hoverRating || selectedRating)
                          ? 'fill-accent text-accent'
                          : 'text-muted-foreground/30 hover:text-accent/50'
                      )}
                    />
                  </button>
                ))}
                {(hoverRating > 0 || selectedRating > 0) && (
                  <span className="text-sm text-muted-foreground ml-2">
                    {starLabels[(hoverRating || selectedRating) as keyof typeof starLabels]}
                  </span>
                )}
              </div>
            </div>

            {/* Review Form */}
            {showReviewForm && (
              <div className="space-y-3 animate-in slide-in-from-top-2">
                <Textarea
                  placeholder={t('ratings.reviewPlaceholder')}
                  value={review}
                  onChange={(e) => setReview(e.target.value)}
                  rows={3}
                />
                <div className="flex gap-2">
                  <Button onClick={handleSubmitRating} disabled={isSubmitting}>
                    {isSubmitting && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
                    {userRating ? t('common.save') : t('common.submit')}
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => setShowReviewForm(false)}
                    disabled={isSubmitting}
                  >
                    {t('common.cancel')}
                  </Button>
                </div>
              </div>
            )}
          </>
        )}

        {!isAuthenticated && (
          <p className="text-sm text-muted-foreground">
            {locale === 'kk'
              ? 'Бағалау үшін жүйеге кіріңіз'
              : 'Войдите, чтобы оценить материал'}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
