"""
DRF serializers for API endpoints.
"""
from rest_framework import serializers
from .models import CustomUser, Publisher, Article, Newsletter


class CustomUserSerializer(serializers.ModelSerializer):
    """Serializer for CustomUser model."""
    
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role']
        read_only_fields = ['id']


class PublisherSerializer(serializers.ModelSerializer):
    """Serializer for Publisher model."""
    editors_count = serializers.SerializerMethodField()
    journalists_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Publisher
        fields = ['id', 'name', 'description', 'website', 'editors_count', 'journalists_count', 'created_at']
        read_only_fields = ['id', 'created_at']
    
    def get_editors_count(self, obj):
        return obj.editors.count()
    
    def get_journalists_count(self, obj):
        return obj.journalists.count()


class ArticleDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for Article model."""
    author = CustomUserSerializer(read_only=True)
    publisher = PublisherSerializer(read_only=True)
    approved_by = CustomUserSerializer(read_only=True)
    
    class Meta:
        model = Article
        fields = ['id', 'title', 'content', 'author', 'publisher', 'is_approved', 
                  'approved_by', 'approved_at', 'featured_image', 'created_at', 'updated_at']
        read_only_fields = ['id', 'is_approved', 'approved_by', 'approved_at', 'created_at', 'updated_at']


class ArticleListSerializer(serializers.ModelSerializer):
    """List serializer for Article model (lighter version)."""
    author_name = serializers.CharField(source='author.get_full_name', read_only=True)
    publisher_name = serializers.CharField(source='publisher.name', read_only=True)
    
    class Meta:
        model = Article
        fields = ['id', 'title', 'author_name', 'publisher_name', 'is_approved', 'created_at']
        read_only_fields = fields


class NewsletterDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for Newsletter model."""
    publisher = PublisherSerializer(read_only=True)
    journalist = CustomUserSerializer(read_only=True)
    subscribers_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Newsletter
        fields = ['id', 'title', 'description', 'publisher', 'journalist', 'subscribers_count', 'created_at']
        read_only_fields = ['id', 'created_at']
    
    def get_subscribers_count(self, obj):
        return obj.subscribers.count()


class NewsletterListSerializer(serializers.ModelSerializer):
    """List serializer for Newsletter model."""
    source = serializers.SerializerMethodField()
    
    class Meta:
        model = Newsletter
        fields = ['id', 'title', 'source', 'created_at']
        read_only_fields = fields
    
    def get_source(self, obj):
        return obj.publisher.name if obj.publisher else obj.journalist.get_full_name()
