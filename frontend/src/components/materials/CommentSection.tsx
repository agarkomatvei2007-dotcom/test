'use client';

import * as React from 'react';
import { useTranslations, useLocale } from 'next-intl';
import { MessageSquare, Reply, MoreVertical, Trash2, Edit, Loader2, ChevronDown } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useToast } from '@/hooks/use-toast';
import { useAuthStore } from '@/stores/auth';
import { api } from '@/services/api';
import { formatRelativeTime, getInitials } from '@/lib/utils';
import type { Comment, Locale } from '@/types';

interface CommentSectionProps {
  materialId: string;
}

export function CommentSection({ materialId }: CommentSectionProps) {
  const t = useTranslations();
  const locale = useLocale() as Locale;
  const { toast } = useToast();
  const { user, isAuthenticated } = useAuthStore();

  const [comments, setComments] = React.useState<Comment[]>([]);
  const [isLoading, setIsLoading] = React.useState(true);
  const [newComment, setNewComment] = React.useState('');
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [replyingTo, setReplyingTo] = React.useState<string | null>(null);
  const [editingId, setEditingId] = React.useState<string | null>(null);
  const [editContent, setEditContent] = React.useState('');

  // Fetch comments
  React.useEffect(() => {
    const fetchComments = async () => {
      try {
        const result = await api.get<{ items: Comment[] }>(`/comments/material/${materialId}`);
        setComments(result.items);
      } catch (error) {
        console.error('Failed to fetch comments:', error);
      } finally {
        setIsLoading(false);
      }
    };
    fetchComments();
  }, [materialId]);

  const handleSubmitComment = async (parentId?: string) => {
    if (!isAuthenticated) {
      toast({
        title: t('errors.unauthorized'),
        variant: 'destructive',
      });
      return;
    }

    const content = parentId ? newComment : newComment;
    if (!content.trim()) return;

    setIsSubmitting(true);
    try {
      const result = await api.post<Comment>(`/comments/material/${materialId}`, {
        content,
        parent_id: parentId,
      });

      if (parentId) {
        // Add reply to parent comment
        setComments((prev) =>
          prev.map((c) =>
            c.id === parentId
              ? { ...c, replies: [...(c.replies || []), result], repliesCount: (c.repliesCount || 0) + 1 }
              : c
          )
        );
        setReplyingTo(null);
      } else {
        // Add new top-level comment
        setComments((prev) => [result, ...prev]);
      }
      setNewComment('');
      toast({
        title: locale === 'kk' ? 'Пікір қосылды' : 'Комментарий добавлен',
        variant: 'success',
      });
    } catch (error) {
      toast({
        title: t('common.error'),
        variant: 'destructive',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleEditComment = async (commentId: string) => {
    if (!editContent.trim()) return;

    setIsSubmitting(true);
    try {
      await api.put(`/comments/${commentId}`, { content: editContent });
      setComments((prev) =>
        prev.map((c) =>
          c.id === commentId ? { ...c, content: editContent, isEdited: true } : c
        )
      );
      setEditingId(null);
      setEditContent('');
      toast({
        title: locale === 'kk' ? 'Пікір өңделді' : 'Комментарий отредактирован',
        variant: 'success',
      });
    } catch (error) {
      toast({
        title: t('common.error'),
        variant: 'destructive',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDeleteComment = async (commentId: string) => {
    try {
      await api.delete(`/comments/${commentId}`);
      setComments((prev) => prev.filter((c) => c.id !== commentId));
      toast({
        title: locale === 'kk' ? 'Пікір жойылды' : 'Комментарий удален',
        variant: 'success',
      });
    } catch (error) {
      toast({
        title: t('common.error'),
        variant: 'destructive',
      });
    }
  };

  const renderComment = (comment: Comment, isReply = false) => {
    const isOwner = user?.id === comment.userId;
    const isEditing = editingId === comment.id;

    return (
      <div key={comment.id} className={`flex gap-3 ${isReply ? 'ml-12 mt-3' : ''}`}>
        <Avatar className="h-8 w-8 flex-shrink-0">
          <AvatarImage src={comment.user.avatar} />
          <AvatarFallback className="text-xs">
            {getInitials(comment.user.firstName, comment.user.lastName)}
          </AvatarFallback>
        </Avatar>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="font-medium text-sm">
              {comment.user.firstName} {comment.user.lastName}
            </span>
            <span className="text-xs text-muted-foreground">
              {formatRelativeTime(comment.createdAt, locale)}
            </span>
            {comment.isEdited && (
              <span className="text-xs text-muted-foreground">
                ({locale === 'kk' ? 'өңделген' : 'изменён'})
              </span>
            )}
          </div>

          {isEditing ? (
            <div className="space-y-2">
              <Textarea
                value={editContent}
                onChange={(e) => setEditContent(e.target.value)}
                rows={2}
              />
              <div className="flex gap-2">
                <Button
                  size="sm"
                  onClick={() => handleEditComment(comment.id)}
                  disabled={isSubmitting}
                >
                  {isSubmitting && <Loader2 className="h-4 w-4 mr-1 animate-spin" />}
                  {t('common.save')}
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    setEditingId(null);
                    setEditContent('');
                  }}
                >
                  {t('common.cancel')}
                </Button>
              </div>
            </div>
          ) : (
            <>
              <p className="text-sm text-foreground whitespace-pre-wrap">{comment.content}</p>

              <div className="flex items-center gap-2 mt-2">
                {isAuthenticated && !isReply && (
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-7 px-2"
                    onClick={() => setReplyingTo(replyingTo === comment.id ? null : comment.id)}
                  >
                    <Reply className="h-3 w-3 mr-1" />
                    {t('comments.reply')}
                  </Button>
                )}

                {isOwner && (
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="sm" className="h-7 w-7 p-0">
                        <MoreVertical className="h-4 w-4" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="start">
                      <DropdownMenuItem
                        onClick={() => {
                          setEditingId(comment.id);
                          setEditContent(comment.content);
                        }}
                      >
                        <Edit className="h-4 w-4 mr-2" />
                        {t('comments.editComment')}
                      </DropdownMenuItem>
                      <DropdownMenuItem
                        className="text-destructive"
                        onClick={() => handleDeleteComment(comment.id)}
                      >
                        <Trash2 className="h-4 w-4 mr-2" />
                        {t('comments.deleteComment')}
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                )}
              </div>
            </>
          )}

          {/* Reply Form */}
          {replyingTo === comment.id && (
            <div className="mt-3 space-y-2">
              <Textarea
                placeholder={t('comments.replyPlaceholder')}
                value={newComment}
                onChange={(e) => setNewComment(e.target.value)}
                rows={2}
              />
              <div className="flex gap-2">
                <Button
                  size="sm"
                  onClick={() => handleSubmitComment(comment.id)}
                  disabled={isSubmitting}
                >
                  {isSubmitting && <Loader2 className="h-4 w-4 mr-1 animate-spin" />}
                  {t('common.submit')}
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    setReplyingTo(null);
                    setNewComment('');
                  }}
                >
                  {t('common.cancel')}
                </Button>
              </div>
            </div>
          )}

          {/* Replies */}
          {comment.replies && comment.replies.length > 0 && (
            <div className="mt-3 space-y-3">
              {comment.replies.map((reply) => renderComment(reply, true))}
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <MessageSquare className="h-5 w-5" />
        <h2 className="text-lg font-semibold">{t('comments.title')}</h2>
        <span className="text-muted-foreground">({comments.length})</span>
      </div>

      {/* New Comment Form */}
      {isAuthenticated ? (
        <div className="flex gap-3">
          <Avatar className="h-8 w-8">
            <AvatarImage src={user?.avatar} />
            <AvatarFallback className="text-xs">
              {getInitials(user?.firstName, user?.lastName)}
            </AvatarFallback>
          </Avatar>
          <div className="flex-1 space-y-2">
            <Textarea
              placeholder={t('comments.commentPlaceholder')}
              value={newComment}
              onChange={(e) => setNewComment(e.target.value)}
              rows={3}
            />
            <Button
              onClick={() => handleSubmitComment()}
              disabled={isSubmitting || !newComment.trim()}
            >
              {isSubmitting && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              {t('comments.addComment')}
            </Button>
          </div>
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">
          {locale === 'kk'
            ? 'Пікір қалдыру үшін жүйеге кіріңіз'
            : 'Войдите, чтобы оставить комментарий'}
        </p>
      )}

      {/* Comments List */}
      {isLoading ? (
        <div className="flex justify-center py-8">
          <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
        </div>
      ) : comments.length === 0 ? (
        <p className="text-center text-muted-foreground py-8">
          {t('comments.noComments')}
        </p>
      ) : (
        <div className="space-y-6">{comments.map((comment) => renderComment(comment))}</div>
      )}
    </div>
  );
}
