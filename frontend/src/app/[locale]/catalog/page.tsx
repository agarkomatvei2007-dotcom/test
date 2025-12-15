'use client';

import * as React from 'react';
import { useSearchParams, useRouter, useParams } from 'next/navigation';
import { useTranslations } from 'next-intl';
import { Search, Filter, X, ChevronDown, Grid, List } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { MaterialGrid } from '@/components/materials/MaterialGrid';
import { materialsService } from '@/services/materials';
import type { MaterialListItem, MaterialType, SearchParams as SearchParamsType } from '@/types';

const materialTypes: { value: MaterialType; labelRu: string; labelKk: string }[] = [
  { value: 'video', labelRu: 'Видео', labelKk: 'Видео' },
  { value: 'document', labelRu: 'Документ', labelKk: 'Құжат' },
  { value: 'presentation', labelRu: 'Презентация', labelKk: 'Презентация' },
  { value: 'other', labelRu: 'Другое', labelKk: 'Басқа' },
];

const sortOptions = [
  { value: 'newest', labelRu: 'Новизне', labelKk: 'Жаңалық' },
  { value: 'rating', labelRu: 'Рейтингу', labelKk: 'Рейтинг' },
  { value: 'views', labelRu: 'Просмотрам', labelKk: 'Қаралым' },
  { value: 'downloads', labelRu: 'Скачиваниям', labelKk: 'Жүктелім' },
];

const grades = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12'];

export default function CatalogPage() {
  const t = useTranslations();
  const router = useRouter();
  const params = useParams();
  const locale = params.locale as string;
  const searchParams = useSearchParams();

  const [materials, setMaterials] = React.useState<MaterialListItem[]>([]);
  const [isLoading, setIsLoading] = React.useState(true);
  const [totalPages, setTotalPages] = React.useState(1);
  const [showFilters, setShowFilters] = React.useState(false);

  // Parse search params
  const currentPage = parseInt(searchParams.get('page') || '1');
  const currentQuery = searchParams.get('q') || '';
  const currentType = searchParams.get('type') as MaterialType | undefined;
  const currentGrade = searchParams.get('grade') || '';
  const currentSort = searchParams.get('sort') || 'newest';

  const [searchQuery, setSearchQuery] = React.useState(currentQuery);

  // Fetch materials
  React.useEffect(() => {
    const fetchMaterials = async () => {
      setIsLoading(true);
      try {
        const params: SearchParamsType = {
          page: currentPage,
          pageSize: 12,
          sortBy: currentSort as any,
        };
        if (currentQuery) params.query = currentQuery;
        if (currentType) params.type = currentType;
        if (currentGrade) params.grade = currentGrade;

        const result = await materialsService.getAll(params);
        setMaterials(result.items);
        setTotalPages(result.totalPages);
      } catch (error) {
        console.error('Failed to fetch materials:', error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchMaterials();
  }, [currentPage, currentQuery, currentType, currentGrade, currentSort]);

  const updateSearchParams = (updates: Record<string, string | undefined>) => {
    const newParams = new URLSearchParams(searchParams.toString());
    Object.entries(updates).forEach(([key, value]) => {
      if (value) {
        newParams.set(key, value);
      } else {
        newParams.delete(key);
      }
    });
    // Reset to page 1 when filters change
    if (!updates.page) {
      newParams.set('page', '1');
    }
    router.push(`/${locale}/catalog?${newParams.toString()}`);
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    updateSearchParams({ q: searchQuery || undefined });
  };

  const clearFilters = () => {
    router.push(`/${locale}/catalog`);
    setSearchQuery('');
  };

  const activeFiltersCount = [currentType, currentGrade, currentQuery].filter(Boolean).length;

  return (
    <div className="container py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">{t('nav.catalog')}</h1>
        <p className="text-muted-foreground">
          {locale === 'kk'
            ? 'Барлық әдістемелік материалдарды қараңыз'
            : 'Просмотрите все методические материалы'}
        </p>
      </div>

      {/* Search and Filters Bar */}
      <div className="flex flex-col lg:flex-row gap-4 mb-6">
        {/* Search */}
        <form onSubmit={handleSearch} className="flex-1">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              type="search"
              placeholder={t('search.placeholder')}
              className="pl-10 pr-20"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            <Button
              type="submit"
              size="sm"
              className="absolute right-1 top-1/2 -translate-y-1/2"
            >
              {t('common.search')}
            </Button>
          </div>
        </form>

        {/* Filter toggle */}
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            onClick={() => setShowFilters(!showFilters)}
            className="gap-2"
          >
            <Filter className="h-4 w-4" />
            {t('common.filter')}
            {activeFiltersCount > 0 && (
              <Badge variant="secondary" className="ml-1">
                {activeFiltersCount}
              </Badge>
            )}
          </Button>

          {/* Sort */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="outline" className="gap-2">
                {t('common.sort')}
                <ChevronDown className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              {sortOptions.map((option) => (
                <DropdownMenuItem
                  key={option.value}
                  onClick={() => updateSearchParams({ sort: option.value })}
                  className={currentSort === option.value ? 'bg-accent' : ''}
                >
                  {locale === 'kk' ? option.labelKk : option.labelRu}
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>

      {/* Filters Panel */}
      {showFilters && (
        <div className="bg-muted/50 rounded-lg p-4 mb-6">
          <div className="flex flex-wrap gap-6">
            {/* Type filter */}
            <div className="space-y-2">
              <Label>{t('materials.title')}</Label>
              <div className="flex flex-wrap gap-2">
                {materialTypes.map((type) => (
                  <Button
                    key={type.value}
                    variant={currentType === type.value ? 'default' : 'outline'}
                    size="sm"
                    onClick={() =>
                      updateSearchParams({
                        type: currentType === type.value ? undefined : type.value,
                      })
                    }
                  >
                    {locale === 'kk' ? type.labelKk : type.labelRu}
                  </Button>
                ))}
              </div>
            </div>

            {/* Grade filter */}
            <div className="space-y-2">
              <Label>{t('materials.grade')}</Label>
              <div className="flex flex-wrap gap-2">
                {grades.map((grade) => (
                  <Button
                    key={grade}
                    variant={currentGrade === grade ? 'default' : 'outline'}
                    size="sm"
                    onClick={() =>
                      updateSearchParams({
                        grade: currentGrade === grade ? undefined : grade,
                      })
                    }
                  >
                    {grade}
                  </Button>
                ))}
              </div>
            </div>
          </div>

          {/* Clear filters */}
          {activeFiltersCount > 0 && (
            <div className="mt-4 pt-4 border-t">
              <Button variant="ghost" size="sm" onClick={clearFilters}>
                <X className="h-4 w-4 mr-2" />
                {t('search.clearFilters')}
              </Button>
            </div>
          )}
        </div>
      )}

      {/* Active filters badges */}
      {activeFiltersCount > 0 && !showFilters && (
        <div className="flex flex-wrap gap-2 mb-6">
          {currentQuery && (
            <Badge variant="secondary" className="gap-1">
              {t('common.search')}: {currentQuery}
              <button onClick={() => updateSearchParams({ q: undefined })}>
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
          {currentType && (
            <Badge variant="secondary" className="gap-1">
              {materialTypes.find((t) => t.value === currentType)?.[
                locale === 'kk' ? 'labelKk' : 'labelRu'
              ]}
              <button onClick={() => updateSearchParams({ type: undefined })}>
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
          {currentGrade && (
            <Badge variant="secondary" className="gap-1">
              {currentGrade} {locale === 'kk' ? 'сынып' : 'класс'}
              <button onClick={() => updateSearchParams({ grade: undefined })}>
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
          <Button variant="ghost" size="sm" onClick={clearFilters}>
            {t('search.clearFilters')}
          </Button>
        </div>
      )}

      {/* Materials Grid */}
      <MaterialGrid
        materials={materials}
        isLoading={isLoading}
        emptyMessage={t('common.noResults')}
      />

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex justify-center gap-2 mt-8">
          <Button
            variant="outline"
            disabled={currentPage <= 1}
            onClick={() => updateSearchParams({ page: String(currentPage - 1) })}
          >
            {t('common.previous')}
          </Button>
          <div className="flex items-center gap-1">
            {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
              let pageNum: number;
              if (totalPages <= 5) {
                pageNum = i + 1;
              } else if (currentPage <= 3) {
                pageNum = i + 1;
              } else if (currentPage >= totalPages - 2) {
                pageNum = totalPages - 4 + i;
              } else {
                pageNum = currentPage - 2 + i;
              }
              return (
                <Button
                  key={pageNum}
                  variant={currentPage === pageNum ? 'default' : 'outline'}
                  size="icon"
                  onClick={() => updateSearchParams({ page: String(pageNum) })}
                >
                  {pageNum}
                </Button>
              );
            })}
          </div>
          <Button
            variant="outline"
            disabled={currentPage >= totalPages}
            onClick={() => updateSearchParams({ page: String(currentPage + 1) })}
          >
            {t('common.next')}
          </Button>
        </div>
      )}
    </div>
  );
}
