from django.contrib import admin
from .models import Post, PostImage, Comment, Story, Hashtag, SavedPost


class PostImageInline(admin.TabularInline):
    model = PostImage
    extra = 1


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'caption', 'created_at', 'likes_count']
    list_filter = ['created_at']
    search_fields = ['user__username', 'caption']
    inlines = [PostImageInline]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['user', 'post', 'text', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'text']


@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    list_display = ['user', 'created_at', 'expires_at']


admin.site.register(Hashtag)
admin.site.register(SavedPost)
