"""
URL configuration for news_project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from news_app.views import (
    home, dashboard, list_users, create_user,
    my_articles, article_create, article_edit, article_delete,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('news_app.urls')),  # API endpoints
    path('', home, name='home'),  # Directly map the root URL to the home view
    path('dashboard/', dashboard, name='dashboard'),
    path('users/', list_users, name='users-list'),
    path('users/new/', create_user, name='users-create'),
    # Journalist Articles
    path('articles/', my_articles, name='articles-list'),
    path('articles/new/', article_create, name='articles-create'),
    path('articles/<int:article_id>/edit/', article_edit, name='articles-edit'),
    path('articles/<int:article_id>/delete/', article_delete, name='articles-delete'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
