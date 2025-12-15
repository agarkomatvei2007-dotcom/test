'use client';

import Link from 'next/link';
import { useTranslations, useLocale } from 'next-intl';
import { BookOpen, Github, Mail } from 'lucide-react';
import type { Locale } from '@/i18n';

export function Footer() {
  const t = useTranslations();
  const locale = useLocale() as Locale;
  const currentYear = new Date().getFullYear();

  const footerLinks = [
    {
      title: t('categories.title'),
      links: [
        { href: `/${locale}/categories/primary`, label: locale === 'kk' ? 'Бастауыш сынып' : 'Начальная школа' },
        { href: `/${locale}/categories/secondary`, label: locale === 'kk' ? 'Орта мектеп' : 'Средняя школа' },
        { href: `/${locale}/categories/high`, label: locale === 'kk' ? 'Жоғары сынып' : 'Старшая школа' },
        { href: `/${locale}/categories/preschool`, label: locale === 'kk' ? 'Мектепке дейінгі' : 'Дошкольное' },
      ],
    },
    {
      title: t('materials.title'),
      links: [
        { href: `/${locale}/catalog?type=video`, label: t('materials.video') },
        { href: `/${locale}/catalog?type=document`, label: t('materials.document') },
        { href: `/${locale}/catalog?type=presentation`, label: t('materials.presentation') },
        { href: `/${locale}/popular`, label: t('nav.popular') },
      ],
    },
    {
      title: t('footer.about'),
      links: [
        { href: `/${locale}/about`, label: t('footer.about') },
        { href: `/${locale}/help`, label: t('footer.help') },
        { href: `/${locale}/terms`, label: t('footer.terms') },
        { href: `/${locale}/privacy`, label: t('footer.privacy') },
      ],
    },
  ];

  return (
    <footer className="border-t bg-muted/50">
      <div className="container py-12">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-8">
          {/* Brand */}
          <div className="lg:col-span-2">
            <Link href={`/${locale}`} className="flex items-center space-x-2 mb-4">
              <BookOpen className="h-6 w-6 text-primary" />
              <span className="font-bold text-lg">{t('common.appName')}</span>
            </Link>
            <p className="text-sm text-muted-foreground mb-4 max-w-sm">
              {locale === 'kk'
                ? 'Қазақстан мұғалімдері үшін әдістемелік материалдар платформасы'
                : 'Платформа методических материалов для учителей Казахстана'}
            </p>
            <div className="flex items-center space-x-4">
              <a
                href="mailto:support@metodkopilka.kz"
                className="text-muted-foreground hover:text-foreground transition-colors"
              >
                <Mail className="h-5 w-5" />
              </a>
              <a
                href="https://github.com"
                target="_blank"
                rel="noopener noreferrer"
                className="text-muted-foreground hover:text-foreground transition-colors"
              >
                <Github className="h-5 w-5" />
              </a>
            </div>
          </div>

          {/* Links */}
          {footerLinks.map((section) => (
            <div key={section.title}>
              <h3 className="font-semibold mb-4">{section.title}</h3>
              <ul className="space-y-2">
                {section.links.map((link) => (
                  <li key={link.href}>
                    <Link
                      href={link.href}
                      className="text-sm text-muted-foreground hover:text-foreground transition-colors"
                    >
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        {/* Bottom */}
        <div className="mt-12 pt-8 border-t">
          <div className="flex flex-col md:flex-row justify-between items-center gap-4">
            <p className="text-sm text-muted-foreground">
              {t('footer.copyright', { year: currentYear })}
            </p>
            <div className="flex items-center space-x-4 text-sm text-muted-foreground">
              <Link href={`/${locale}/terms`} className="hover:text-foreground transition-colors">
                {t('footer.terms')}
              </Link>
              <Link href={`/${locale}/privacy`} className="hover:text-foreground transition-colors">
                {t('footer.privacy')}
              </Link>
              <Link href={`/${locale}/contact`} className="hover:text-foreground transition-colors">
                {t('footer.contact')}
              </Link>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}
