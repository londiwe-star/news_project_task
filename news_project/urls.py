"""
URL configuration for news_project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from news_app.views import home

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('news_app.urls')),  # API endpoints
    path('', home, name='home'),  # Directly map the root URL to the home view
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
