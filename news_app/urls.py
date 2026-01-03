"""
URL routing for news application.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# API Router
router = DefaultRouter()
router.register(r'articles', views.ArticleViewSet, basename='article')
router.register(r'newsletters', views.NewsletterViewSet, basename='newsletter')
router.register(r'publishers', views.PublisherViewSet, basename='publisher')

# URL Patterns
urlpatterns = [
    # API endpoints (mounted at /api/ by project urls)
    path('', include(router.urls)),
    
    # Article views
    path('articles/', views.article_list, name='article_list'),
    path('articles/<int:pk>/', views.article_detail, name='article_detail'),
    path('articles/pending/', views.pending_articles, name='pending_articles'),
    path('articles/<int:article_id>/approve/', views.approve_article, name='approve_article'),
    
    # Publisher views
    path('publishers/', views.publisher_list, name='publisher_list'),
    path('publishers/<int:pk>/', views.publisher_detail, name='publisher_detail'),
    path('publishers/<int:publisher_id>/subscribe/', views.subscribe_publisher, name='subscribe_publisher'),
    path('publishers/<int:publisher_id>/unsubscribe/', views.unsubscribe_publisher, name='unsubscribe_publisher'),
]
