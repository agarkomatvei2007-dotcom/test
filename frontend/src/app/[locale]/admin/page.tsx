'use client';

import * as React from 'react';
import { useTranslations, useLocale } from 'next-intl';
import Link from 'next/link';
import {
  Users,
  FileText,
  Eye,
  Clock,
  TrendingUp,
  TrendingDown,
  ArrowRight,
  Loader2,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { api } from '@/services/api';
import { formatNumber, formatRelativeTime } from '@/lib/utils';
import type { Locale, AdminStats, ModerationItem } from '@/types';

export default function AdminDashboardPage() {
  const t = useTranslations();
  const locale = useLocale() as Locale;

  const [stats, setStats] = React.useState<AdminStats | null>(null);
  const [pendingItems, setPendingItems] = React.useState<ModerationItem[]>([]);
  const [isLoading, setIsLoading] = React.useState(true);

  React.useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsData, pendingData] = await Promise.all([
          api.get<AdminStats>('/admin/stats'),
          api.get<{ items: ModerationItem[] }>('/materials/moderation/pending?page_size=5'),
        ]);
        setStats(statsData);
        setPendingItems(pendingData.items);
      } catch (error) {
        console.error('Failed to fetch admin data:', error);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, []);

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const statCards = [
    {
      title: t('admin.totalUsers'),
      value: stats?.totalUsers || 0,
      change: stats?.usersGrowth || 0,
      icon: Users,
      color: 'text-blue-500',
    },
    {
      title: t('admin.totalMaterials'),
      value: stats?.totalMaterials || 0,
      change: stats?.materialsGrowth || 0,
      icon: FileText,
      color: 'text-green-500',
    },
    {
      title: t('admin.pendingModeration'),
      value: stats?.pendingModeration || 0,
      icon: Clock,
      color: 'text-orange-500',
    },
    {
      title: t('admin.todayViews'),
      value: stats?.todayViews || 0,
      icon: Eye,
      color: 'text-purple-500',
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">{t('admin.dashboard')}</h1>
        <p className="text-muted-foreground">
          {locale === 'kk'
            ? 'Платформа статистикасы мен басқару'
            : 'Статистика и управление платформой'}
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card) => (
          <Card key={card.title}>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {card.title}
              </CardTitle>
              <card.icon className={`h-4 w-4 ${card.color}`} />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {formatNumber(card.value, locale)}
              </div>
              {card.change !== undefined && (
                <p
                  className={`text-xs flex items-center gap-1 mt-1 ${
                    card.change >= 0 ? 'text-green-500' : 'text-red-500'
                  }`}
                >
                  {card.change >= 0 ? (
                    <TrendingUp className="h-3 w-3" />
                  ) : (
                    <TrendingDown className="h-3 w-3" />
                  )}
                  {Math.abs(card.change)}%{' '}
                  {locale === 'kk' ? 'өткен аптадан' : 'с прошлой недели'}
                </p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Moderation Queue */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>{t('admin.moderationQueue')}</CardTitle>
              <CardDescription>
                {locale === 'kk'
                  ? 'Тексеруді күтіп тұрған материалдар'
                  : 'Материалы, ожидающие проверки'}
              </CardDescription>
            </div>
            <Button asChild variant="outline" size="sm">
              <Link href={`/${locale}/admin/moderation`}>
                {t('common.seeAll')}
                <ArrowRight className="h-4 w-4 ml-2" />
              </Link>
            </Button>
          </CardHeader>
          <CardContent>
            {pendingItems.length === 0 ? (
              <p className="text-sm text-muted-foreground text-center py-6">
                {t('admin.noItemsToModerate')}
              </p>
            ) : (
              <div className="space-y-4">
                {pendingItems.map((item) => (
                  <div
                    key={item.material.id}
                    className="flex items-start justify-between gap-4 pb-4 border-b last:border-0 last:pb-0"
                  >
                    <div className="min-w-0">
                      <Link
                        href={`/${locale}/admin/moderation/${item.material.id}`}
                        className="font-medium text-sm hover:text-primary line-clamp-1"
                      >
                        {locale === 'kk' && item.material.titleKk
                          ? item.material.titleKk
                          : item.material.titleRu}
                      </Link>
                      <p className="text-xs text-muted-foreground mt-1">
                        {item.author.firstName} {item.author.lastName} •{' '}
                        {formatRelativeTime(item.submittedAt, locale)}
                      </p>
                    </div>
                    <Badge variant="secondary">
                      {t(`materials.${item.material.type}`)}
                    </Badge>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Quick Actions */}
        <Card>
          <CardHeader>
            <CardTitle>
              {locale === 'kk' ? 'Жылдам әрекеттер' : 'Быстрые действия'}
            </CardTitle>
            <CardDescription>
              {locale === 'kk'
                ? 'Жиі қолданылатын функциялар'
                : 'Часто используемые функции'}
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-2">
            <Button asChild variant="outline" className="justify-start">
              <Link href={`/${locale}/admin/users`}>
                <Users className="h-4 w-4 mr-2" />
                {t('admin.userManagement')}
              </Link>
            </Button>
            <Button asChild variant="outline" className="justify-start">
              <Link href={`/${locale}/admin/moderation`}>
                <Clock className="h-4 w-4 mr-2" />
                {t('admin.moderation')} ({stats?.pendingModeration || 0})
              </Link>
            </Button>
            <Button asChild variant="outline" className="justify-start">
              <Link href={`/${locale}/admin/categories`}>
                <FileText className="h-4 w-4 mr-2" />
                {t('admin.categories')}
              </Link>
            </Button>
            <Button asChild variant="outline" className="justify-start">
              <Link href={`/${locale}/admin/statistics`}>
                <Eye className="h-4 w-4 mr-2" />
                {t('admin.statistics')}
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Recent Activity */}
      <Card>
        <CardHeader>
          <CardTitle>
            {locale === 'kk' ? 'Соңғы белсенділік' : 'Последняя активность'}
          </CardTitle>
          <CardDescription>
            {locale === 'kk'
              ? 'Платформадағы соңғы әрекеттер'
              : 'Последние действия на платформе'}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {[1, 2, 3, 4, 5].map((i) => (
              <div
                key={i}
                className="flex items-center gap-4 pb-4 border-b last:border-0 last:pb-0"
              >
                <div className="h-2 w-2 rounded-full bg-green-500" />
                <div className="flex-1">
                  <p className="text-sm">
                    {locale === 'kk'
                      ? `Жаңа материал жүктелді: Материал ${i}`
                      : `Загружен новый материал: Материал ${i}`}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {formatRelativeTime(new Date(Date.now() - i * 3600000), locale)}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
