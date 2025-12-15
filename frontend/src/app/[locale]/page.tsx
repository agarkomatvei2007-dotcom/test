import { useTranslations } from 'next-intl';
import Link from 'next/link';
import { ArrowRight, BookOpen, Video, FileText, Users, Star, TrendingUp } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export default function HomePage() {
  const t = useTranslations();

  const features = [
    {
      icon: Video,
      title: 'Видеоуроки',
      description: 'Качественные видеоматериалы от лучших педагогов страны',
    },
    {
      icon: FileText,
      title: 'Документы',
      description: 'Методические разработки, планы уроков и рабочие программы',
    },
    {
      icon: Users,
      title: 'Сообщество',
      description: 'Обмен опытом с коллегами со всего Казахстана',
    },
    {
      icon: Star,
      title: 'Рейтинги',
      description: 'Система оценок помогает найти лучшие материалы',
    },
  ];

  const stats = [
    { value: '10,000+', label: 'Материалов' },
    { value: '5,000+', label: 'Педагогов' },
    { value: '17', label: 'Регионов' },
    { value: '4.8', label: 'Средний рейтинг' },
  ];

  return (
    <div className="flex flex-col">
      {/* Hero Section */}
      <section className="relative py-20 lg:py-32 overflow-hidden">
        <div className="absolute inset-0 kz-gradient opacity-5" />
        <div className="container relative">
          <div className="max-w-3xl mx-auto text-center">
            <h1 className="text-4xl font-bold tracking-tight sm:text-5xl lg:text-6xl mb-6">
              {t('common.appName')}
            </h1>
            <p className="text-xl text-muted-foreground mb-8">
              Платформа для обмена методическими материалами между учителями Казахстана.
              Видеоуроки, презентации, планы уроков и многое другое.
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Button asChild size="lg">
                <Link href="/catalog">
                  {t('nav.catalog')}
                  <ArrowRight className="ml-2 h-5 w-5" />
                </Link>
              </Button>
              <Button asChild variant="outline" size="lg">
                <Link href="/register">{t('nav.register')}</Link>
              </Button>
            </div>
          </div>
        </div>
      </section>

      {/* Stats Section */}
      <section className="py-12 bg-muted/50">
        <div className="container">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
            {stats.map((stat) => (
              <div key={stat.label} className="text-center">
                <div className="text-3xl lg:text-4xl font-bold text-primary mb-2">
                  {stat.value}
                </div>
                <div className="text-sm text-muted-foreground">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20">
        <div className="container">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold mb-4">Возможности платформы</h2>
            <p className="text-muted-foreground max-w-2xl mx-auto">
              Всё необходимое для эффективного обмена опытом и профессионального роста
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {features.map((feature) => (
              <Card key={feature.title} className="card-hover">
                <CardHeader>
                  <feature.icon className="h-10 w-10 text-primary mb-4" />
                  <CardTitle className="text-xl">{feature.title}</CardTitle>
                </CardHeader>
                <CardContent>
                  <CardDescription>{feature.description}</CardDescription>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Popular Materials Section */}
      <section className="py-20 bg-muted/30">
        <div className="container">
          <div className="flex items-center justify-between mb-8">
            <div>
              <h2 className="text-3xl font-bold mb-2">{t('nav.popular')}</h2>
              <p className="text-muted-foreground">
                Самые востребованные материалы этой недели
              </p>
            </div>
            <Button asChild variant="outline">
              <Link href="/popular">
                {t('common.seeAll')}
                <ArrowRight className="ml-2 h-4 w-4" />
              </Link>
            </Button>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {[1, 2, 3, 4].map((i) => (
              <Card key={i} className="material-card">
                <div className="thumbnail bg-muted">
                  <div className="aspect-video flex items-center justify-center">
                    <Video className="h-12 w-12 text-muted-foreground/30" />
                  </div>
                </div>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base line-clamp-2">
                    Пример методического материала #{i}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-between text-sm text-muted-foreground">
                    <span>Автор Материала</span>
                    <div className="flex items-center gap-1">
                      <Star className="h-4 w-4 fill-accent text-accent" />
                      <span>4.{8 - i}</span>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Categories Section */}
      <section className="py-20">
        <div className="container">
          <div className="flex items-center justify-between mb-8">
            <div>
              <h2 className="text-3xl font-bold mb-2">{t('nav.categories')}</h2>
              <p className="text-muted-foreground">
                Найдите материалы по нужной теме
              </p>
            </div>
            <Button asChild variant="outline">
              <Link href="/categories">
                {t('common.seeAll')}
                <ArrowRight className="ml-2 h-4 w-4" />
              </Link>
            </Button>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {[
              { name: 'Начальная школа', count: 1234 },
              { name: 'Математика', count: 856 },
              { name: 'Русский язык', count: 743 },
              { name: 'Казахский язык', count: 621 },
              { name: 'История Казахстана', count: 512 },
              { name: 'Естествознание', count: 489 },
            ].map((category) => (
              <Link
                key={category.name}
                href={`/categories/${category.name.toLowerCase().replace(' ', '-')}`}
                className="flex items-center justify-between p-4 rounded-lg border bg-card hover:bg-accent transition-colors"
              >
                <span className="font-medium">{category.name}</span>
                <span className="text-sm text-muted-foreground">{category.count} материалов</span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 bg-primary text-primary-foreground">
        <div className="container text-center">
          <h2 className="text-3xl font-bold mb-4">
            Присоединяйтесь к сообществу педагогов
          </h2>
          <p className="text-primary-foreground/80 mb-8 max-w-2xl mx-auto">
            Делитесь своими наработками, находите полезные материалы и развивайтесь вместе с коллегами
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Button asChild size="lg" variant="secondary">
              <Link href="/register">
                Начать бесплатно
                <ArrowRight className="ml-2 h-5 w-5" />
              </Link>
            </Button>
            <Button asChild size="lg" variant="outline" className="border-primary-foreground/20 text-primary-foreground hover:bg-primary-foreground/10">
              <Link href="/about">Узнать больше</Link>
            </Button>
          </div>
        </div>
      </section>
    </div>
  );
}
