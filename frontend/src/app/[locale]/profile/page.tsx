'use client';

import * as React from 'react';
import { useRouter, useParams } from 'next/navigation';
import { useTranslations, useLocale } from 'next-intl';
import {
  User,
  Mail,
  MapPin,
  Building,
  Briefcase,
  Calendar,
  Camera,
  Loader2,
  Save,
} from 'lucide-react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Separator } from '@/components/ui/separator';
import { useToast } from '@/hooks/use-toast';
import { useAuthStore } from '@/stores/auth';
import { api } from '@/services/api';
import { getInitials, formatDate, formatNumber } from '@/lib/utils';
import type { Locale, UserProfile } from '@/types';

const profileSchema = z.object({
  firstName: z.string().min(2, 'Минимум 2 символа'),
  lastName: z.string().min(2, 'Минимум 2 символа'),
  bio: z.string().max(500, 'Максимум 500 символов').optional(),
  region: z.string().optional(),
  school: z.string().optional(),
  position: z.string().optional(),
});

type ProfileForm = z.infer<typeof profileSchema>;

const regions = [
  'almaty',
  'astana',
  'shymkent',
  'almaty_region',
  'akmola',
  'aktobe',
  'atyrau',
  'east_kazakhstan',
  'jambyl',
  'west_kazakhstan',
  'karaganda',
  'kostanay',
  'kyzylorda',
  'mangystau',
  'pavlodar',
  'north_kazakhstan',
  'turkestan',
  'ulytau',
  'abai',
  'zhetysu',
];

export default function ProfilePage() {
  const t = useTranslations();
  const locale = useLocale() as Locale;
  const router = useRouter();
  const params = useParams();
  const { toast } = useToast();
  const { user, isAuthenticated, updateUser } = useAuthStore();

  const [profile, setProfile] = React.useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);
  const [isSaving, setIsSaving] = React.useState(false);
  const [isUploadingAvatar, setIsUploadingAvatar] = React.useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isDirty },
    reset,
  } = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
  });

  // Redirect if not authenticated
  React.useEffect(() => {
    if (!isAuthenticated) {
      router.push(`/${locale}/login`);
    }
  }, [isAuthenticated, router, locale]);

  // Fetch profile data
  React.useEffect(() => {
    const fetchProfile = async () => {
      try {
        const data = await api.get<UserProfile>('/users/me/profile');
        setProfile(data);
        reset({
          firstName: data.firstName,
          lastName: data.lastName,
          bio: data.bio || '',
          region: data.region || '',
          school: data.school || '',
          position: data.position || '',
        });
      } catch (error) {
        console.error('Failed to fetch profile:', error);
      } finally {
        setIsLoading(false);
      }
    };

    if (isAuthenticated) {
      fetchProfile();
    }
  }, [isAuthenticated, reset]);

  const onSubmit = async (data: ProfileForm) => {
    setIsSaving(true);
    try {
      const updated = await api.patch<UserProfile>('/users/me', {
        first_name: data.firstName,
        last_name: data.lastName,
        bio: data.bio || null,
        region: data.region || null,
        school: data.school || null,
        position: data.position || null,
      });
      setProfile(updated);
      updateUser({
        firstName: updated.firstName,
        lastName: updated.lastName,
      });
      toast({
        title: t('settings.changesSaved'),
        variant: 'success',
      });
    } catch (error) {
      toast({
        title: t('common.error'),
        variant: 'destructive',
      });
    } finally {
      setIsSaving(false);
    }
  };

  const handleAvatarChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate file
    if (!file.type.startsWith('image/')) {
      toast({
        title: 'Выберите изображение',
        variant: 'destructive',
      });
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      toast({
        title: 'Файл слишком большой (макс. 5 МБ)',
        variant: 'destructive',
      });
      return;
    }

    setIsUploadingAvatar(true);
    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch('/api/v1/users/me/avatar', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${useAuthStore.getState().tokens?.accessToken}`,
        },
        body: formData,
      });

      if (!response.ok) throw new Error('Upload failed');

      const data = await response.json();
      setProfile((prev) => (prev ? { ...prev, avatar: data.avatar_url } : null));
      updateUser({ avatar: data.avatar_url });
      toast({
        title: 'Аватар обновлён',
        variant: 'success',
      });
    } catch (error) {
      toast({
        title: t('common.error'),
        variant: 'destructive',
      });
    } finally {
      setIsUploadingAvatar(false);
    }
  };

  if (isLoading) {
    return (
      <div className="container py-8">
        <div className="flex justify-center py-12">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      </div>
    );
  }

  if (!profile) {
    return null;
  }

  return (
    <div className="container py-8 max-w-4xl">
      <h1 className="text-3xl font-bold mb-8">{t('profile.myProfile')}</h1>

      <div className="grid gap-8 md:grid-cols-3">
        {/* Sidebar with Avatar and Stats */}
        <div className="space-y-6">
          {/* Avatar */}
          <Card>
            <CardContent className="pt-6">
              <div className="flex flex-col items-center">
                <div className="relative">
                  <Avatar className="h-24 w-24">
                    <AvatarImage src={profile.avatar} />
                    <AvatarFallback className="text-2xl">
                      {getInitials(profile.firstName, profile.lastName)}
                    </AvatarFallback>
                  </Avatar>
                  <label
                    htmlFor="avatar-upload"
                    className="absolute bottom-0 right-0 p-1.5 bg-primary text-primary-foreground rounded-full cursor-pointer hover:bg-primary/90 transition-colors"
                  >
                    {isUploadingAvatar ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Camera className="h-4 w-4" />
                    )}
                  </label>
                  <input
                    id="avatar-upload"
                    type="file"
                    accept="image/*"
                    className="hidden"
                    onChange={handleAvatarChange}
                    disabled={isUploadingAvatar}
                  />
                </div>
                <h2 className="mt-4 text-lg font-semibold">
                  {profile.firstName} {profile.lastName}
                </h2>
                <p className="text-sm text-muted-foreground">{profile.email}</p>
                <div className="flex items-center gap-1 mt-2 text-xs text-muted-foreground">
                  <Calendar className="h-3 w-3" />
                  <span>
                    {locale === 'kk' ? 'Тіркелген' : 'Регистрация'}:{' '}
                    {formatDate(profile.createdAt, locale)}
                  </span>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Stats */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">{t('profile.statistics')}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">
                  {t('profile.materialsUploaded')}
                </span>
                <span className="font-medium">{formatNumber(profile.materialsCount, locale)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">{t('profile.totalViews')}</span>
                <span className="font-medium">{formatNumber(profile.totalViews, locale)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">
                  {t('profile.totalDownloads')}
                </span>
                <span className="font-medium">{formatNumber(profile.totalDownloads, locale)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">{t('profile.averageRating')}</span>
                <span className="font-medium">{profile.averageRating.toFixed(1)}</span>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Main Form */}
        <div className="md:col-span-2">
          <Card>
            <CardHeader>
              <CardTitle>{t('profile.editProfile')}</CardTitle>
              <CardDescription>
                {locale === 'kk'
                  ? 'Профиль мәліметтерін өңдеңіз'
                  : 'Обновите информацию о себе'}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
                {/* Name */}
                <div className="grid sm:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="firstName">{t('auth.firstName')}</Label>
                    <Input
                      id="firstName"
                      {...register('firstName')}
                      error={!!errors.firstName}
                    />
                    {errors.firstName && (
                      <p className="text-sm text-destructive">{errors.firstName.message}</p>
                    )}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="lastName">{t('auth.lastName')}</Label>
                    <Input
                      id="lastName"
                      {...register('lastName')}
                      error={!!errors.lastName}
                    />
                    {errors.lastName && (
                      <p className="text-sm text-destructive">{errors.lastName.message}</p>
                    )}
                  </div>
                </div>

                {/* Bio */}
                <div className="space-y-2">
                  <Label htmlFor="bio">{t('profile.bio')}</Label>
                  <Textarea
                    id="bio"
                    {...register('bio')}
                    rows={4}
                    placeholder={
                      locale === 'kk'
                        ? 'Өзіңіз туралы бірнеше сөз...'
                        : 'Расскажите о себе...'
                    }
                  />
                  {errors.bio && (
                    <p className="text-sm text-destructive">{errors.bio.message}</p>
                  )}
                </div>

                <Separator />

                {/* Professional Info */}
                <div className="space-y-4">
                  <h3 className="font-medium">
                    {locale === 'kk' ? 'Кәсіби ақпарат' : 'Профессиональная информация'}
                  </h3>

                  <div className="space-y-2">
                    <Label htmlFor="region">{t('profile.region')}</Label>
                    <select
                      id="region"
                      {...register('region')}
                      className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                    >
                      <option value="">
                        {locale === 'kk' ? 'Өңірді таңдаңыз' : 'Выберите регион'}
                      </option>
                      {regions.map((region) => (
                        <option key={region} value={region}>
                          {t(`regions.${region}`)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="school">{t('profile.school')}</Label>
                    <Input
                      id="school"
                      {...register('school')}
                      placeholder={
                        locale === 'kk'
                          ? 'Мысалы: №15 мектеп-гимназиясы'
                          : 'Например: СШ №15'
                      }
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="position">{t('profile.position')}</Label>
                    <Input
                      id="position"
                      {...register('position')}
                      placeholder={
                        locale === 'kk'
                          ? 'Мысалы: Математика мұғалімі'
                          : 'Например: Учитель математики'
                      }
                    />
                  </div>
                </div>

                <div className="flex justify-end">
                  <Button type="submit" disabled={isSaving || !isDirty}>
                    {isSaving && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
                    <Save className="h-4 w-4 mr-2" />
                    {t('common.save')}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
