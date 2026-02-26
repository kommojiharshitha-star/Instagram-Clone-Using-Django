from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Follow, EmailVerificationToken


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'first_name', 'is_verified', 'email_verified', 'is_private', 'date_joined']
    list_filter = ['is_verified', 'email_verified', 'is_private', 'is_staff']
    search_fields = ['username', 'email', 'first_name']
    fieldsets = UserAdmin.fieldsets + (
        ('Profile', {'fields': ('bio', 'profile_picture', 'website', 'phone_number', 'is_private', 'is_verified', 'email_verified')}),
    )


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ['follower', 'following', 'created_at']
    search_fields = ['follower__username', 'following__username']


@admin.register(EmailVerificationToken)
class EmailVerificationTokenAdmin(admin.ModelAdmin):
    list_display = ['user', 'token', 'created_at']
