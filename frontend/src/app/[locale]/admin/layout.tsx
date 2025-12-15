'use client';

import * as React from 'react';
import Link from 'next/link';
import { usePathname, useRouter, useParams } from 'next/navigation';
import { useTranslations, useLocale } from 'next-intl';
import {
  LayoutDashboard,
  Users,
  FileText,
  FolderTree,
  Tags,
  Shield,
  AlertTriangle,
  BarChart3,
  Settings,
  ChevronLeft,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { cn } from '@/lib/utils';
import { useAuthStore } from '@/stores/auth';
import type { Locale } from '@/types';

interface AdminLayoutProps {
  children: React.ReactNode;
}

export default function AdminLayout({ children }: AdminLayoutProps) {
  const t = useTranslations();
  const locale = useLocale() as Locale;
  const pathname = usePathname();
  const router = useRouter();
  const { user, isAuthenticated } = useAuthStore();

  // Check admin access
  React.useEffect(() => {
    if (!isAuthenticated) {
      router.push(`/${locale}/login`);
      return;
    }
    if (user?.role !== 'admin' && user?.role !== 'moderator') {
      router.push(`/${locale}`);
    }
  }, [isAuthenticated, user, router, locale]);

  if (!isAuthenticated || (user?.role !== 'admin' && user?.role !== 'moderator')) {
    return null;
  }

  const navItems = [
    {
      href: `/${locale}/admin`,
      label: t('admin.dashboard'),
      icon: LayoutDashboard,
      exact: true,
    },
    {
      href: `/${locale}/admin/users`,
      label: t('admin.users'),
      icon: Users,
      adminOnly: true,
    },
    {
      href: `/${locale}/admin/materials`,
      label: t('admin.materials'),
      icon: FileText,
    },
    {
      href: `/${locale}/admin/moderation`,
      label: t('admin.moderation'),
      icon: Shield,
    },
    {
      href: `/${locale}/admin/categories`,
      label: t('admin.categories'),
      icon: FolderTree,
      adminOnly: true,
    },
    {
      href: `/${locale}/admin/tags`,
      label: t('admin.tags'),
      icon: Tags,
    },
    {
      href: `/${locale}/admin/reports`,
      label: t('admin.reports'),
      icon: AlertTriangle,
    },
    {
      href: `/${locale}/admin/statistics`,
      label: t('admin.statistics'),
      icon: BarChart3,
    },
    {
      href: `/${locale}/admin/settings`,
      label: t('admin.settings'),
      icon: Settings,
      adminOnly: true,
    },
  ];

  const filteredNavItems = navItems.filter(
    (item) => !item.adminOnly || user?.role === 'admin'
  );

  const isActive = (href: string, exact?: boolean) => {
    if (exact) {
      return pathname === href;
    }
    return pathname.startsWith(href);
  };

  return (
    <div className="flex min-h-[calc(100vh-4rem)]">
      {/* Sidebar */}
      <aside className="admin-sidebar hidden md:block">
        <div className="p-4">
          <Button asChild variant="ghost" size="sm" className="mb-4">
            <Link href={`/${locale}`}>
              <ChevronLeft className="h-4 w-4 mr-2" />
              {locale === 'kk' ? 'Сайтқа оралу' : 'Вернуться на сайт'}
            </Link>
          </Button>
          <h2 className="font-bold text-lg mb-1">{t('admin.title')}</h2>
          <p className="text-sm text-muted-foreground">
            {user?.role === 'admin'
              ? locale === 'kk'
                ? 'Әкімші'
                : 'Администратор'
              : locale === 'kk'
              ? 'Модератор'
              : 'Модератор'}
          </p>
        </div>
        <Separator />
        <nav className="py-2">
          {filteredNavItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                'admin-sidebar-item',
                isActive(item.href, item.exact) && 'active'
              )}
            >
              <item.icon className="h-5 w-5" />
              {item.label}
            </Link>
          ))}
        </nav>
      </aside>

      {/* Mobile Navigation */}
      <div className="md:hidden fixed bottom-0 left-0 right-0 bg-background border-t z-40">
        <nav className="flex justify-around py-2">
          {filteredNavItems.slice(0, 5).map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                'flex flex-col items-center gap-1 px-3 py-2 text-xs',
                isActive(item.href, item.exact)
                  ? 'text-primary'
                  : 'text-muted-foreground'
              )}
            >
              <item.icon className="h-5 w-5" />
              <span className="truncate">{item.label}</span>
            </Link>
          ))}
        </nav>
      </div>

      {/* Main Content */}
      <main className="flex-1 p-6 pb-20 md:pb-6">{children}</main>
    </div>
  );
}
