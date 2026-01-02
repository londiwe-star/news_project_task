"""
Django admin configuration for news application.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Publisher, Article, Newsletter


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """
    Custom admin for CustomUser model with role-based fields.
    """
    fieldsets = UserAdmin.fieldsets + (
        ('Role Information', {'fields': ('role',)}),
        ('Reader Subscriptions', {'fields': ('publisher_subscriptions', 'journalist_subscriptions')}),
        ('Journalist Content', {'fields': ('published_articles', 'published_newsletters')}),
    )
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'created_at']
    list_filter = ['role', 'created_at', 'groups']
    search_fields = ['username', 'email', 'first_name', 'last_name']


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    """
    Admin for Publisher model with inline editors and journalists.
    """
    list_display = ['name', 'website', 'get_editors_count', 'get_journalists_count', 'created_at']
    search_fields = ['name', 'description']
    filter_horizontal = ['editors', 'journalists']
    readonly_fields = ['created_at', 'updated_at']
    
    def get_editors_count(self, obj):
        return obj.editors.count()
    get_editors_count.short_description = 'Editors'
    
    def get_journalists_count(self, obj):
        return obj.journalists.count()
    get_journalists_count.short_description = 'Journalists'


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    """
    Admin for Article model with approval workflow.
    """
    list_display = ['title', 'author', 'publisher', 'is_approved', 'created_at', 'approved_at']
    list_filter = ['is_approved', 'created_at', 'publisher']
    search_fields = ['title', 'content', 'author__username']
    readonly_fields = ['created_at', 'updated_at', 'approved_at', 'approved_by']
    fieldsets = (
        ('Article Information', {'fields': ('title', 'content', 'featured_image')}),
        ('Author & Publisher', {'fields': ('author', 'publisher')}),
        ('Approval', {'fields': ('is_approved', 'approved_by', 'approved_at')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )
    
    def save_model(self, request, obj, form, change):
        """Override save to track approval by editor."""
        if obj.is_approved and not obj.approved_by and change:
            obj.approved_by = request.user
            from django.utils import timezone
            obj.approved_at = timezone.now()
        super().save_model(request, obj, form, change)


@admin.register(Newsletter)
class NewsletterAdmin(admin.ModelAdmin):
    """
    Admin for Newsletter model.
    """
    list_display = ['title', 'get_source', 'get_subscriber_count', 'created_at']
    list_filter = ['created_at', 'publisher']
    search_fields = ['title', 'description']
    filter_horizontal = ['subscribers']
    readonly_fields = ['created_at', 'updated_at']
    
    def get_source(self, obj):
        return obj.publisher or obj.journalist
    get_source.short_description = 'Source'
    
    def get_subscriber_count(self, obj):
        return obj.subscribers.count()
    get_subscriber_count.short_description = 'Subscribers'
