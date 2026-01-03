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
    approve_article, publisher_create,
    pending_articles, approve_articles_bulk,
    publisher_list, publisher_detail, subscribe_publisher, unsubscribe_publisher,
    newsletters_list, newsletter_create, newsletter_edit, newsletter_delete,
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
    path('articles/<int:article_id>/approve/', approve_article, name='articles-approve'),
    path('articles/pending/', pending_articles, name='articles-pending'),
    path('articles/pending/approve-bulk/', approve_articles_bulk, name='articles-approve-bulk'),
    # Publishers (editor only)
    path('publishers/new/', publisher_create, name='publishers-create'),
    # Publishers (reader browse)
    path('publishers/', publisher_list, name='publishers-list'),
    path('publishers/<int:pk>/', publisher_detail, name='publishers-detail'),
    path('publishers/<int:publisher_id>/subscribe/', subscribe_publisher, name='publishers-subscribe'),
    path('publishers/<int:publisher_id>/unsubscribe/', unsubscribe_publisher, name='publishers-unsubscribe'),
    # Newsletters (editor/journalist)
    path('newsletters/', newsletters_list, name='newsletters-list'),
    path('newsletters/new/', newsletter_create, name='newsletters-create'),
    path('newsletters/<int:newsletter_id>/edit/', newsletter_edit, name='newsletters-edit'),
    path('newsletters/<int:newsletter_id>/delete/', newsletter_delete, name='newsletters-delete'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
