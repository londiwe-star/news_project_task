"""
Views for the news application including API endpoints.
"""
from django.http import HttpResponse
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import Group
from django.views.decorators.http import require_POST
from django.http import HttpResponseForbidden, JsonResponse
from django.utils import timezone
from django.db.models import Q
import logging


def home(request):
    # Get the latest articles to display on the home page
    latest_articles = Article.objects.filter(is_approved=True).order_by('-created_at')[:5]
    return render(request, 'base.html', {
        'latest_articles': latest_articles,
        'user': request.user
    })

@login_required
def dashboard(request):
    user = request.user
    # Basic stats
    total_articles = Article.objects.count()
    approved_articles = Article.objects.filter(is_approved=True).count()
    pending_articles = Article.objects.filter(is_approved=False).count()

    # Role-specific data
    publishers_count = 0
    journalists_count = 0
    if user.role == 'editor' or user.is_superuser:
        # Editors: show pending submissions
        my_articles = Article.objects.filter(is_approved=False).order_by('-created_at')[:10]
    elif user.role == 'journalist':
        # Journalists: show their own recent
        my_articles = Article.objects.filter(author=user).order_by('-created_at')[:10]
    else:
        # Readers: feed from subscriptions (approved only)
        subs_publishers = getattr(user, 'publisher_subscriptions', None)
        subs_journalists = getattr(user, 'journalist_subscriptions', None)
        publishers_count = subs_publishers.count() if subs_publishers is not None else 0
        journalists_count = subs_journalists.count() if subs_journalists is not None else 0
        if publishers_count or journalists_count:
            my_articles = Article.objects.filter(
                is_approved=True
            ).filter(
                Q(publisher__in=subs_publishers.all()) | Q(author__in=subs_journalists.all())
            ).order_by('-created_at')[:10]
        else:
            my_articles = Article.objects.none()

    context = {
        'user': user,
        'total_articles': total_articles,
        'approved_articles': approved_articles,
        'pending_articles': pending_articles,
        'my_articles': my_articles,
        'publishers_count': publishers_count,
        'journalists_count': journalists_count,
    }
    return render(request, 'dashboard.html', context)

from .models import CustomUser, Publisher, Article, Newsletter
from .serializers import (
    ArticleDetailSerializer, ArticleListSerializer,
    NewsletterDetailSerializer, NewsletterListSerializer,
    PublisherSerializer, CustomUserSerializer
)
from .forms import CustomUserCreationForm
from .forms import ArticleForm
from .forms import PublisherForm
from .forms import NewsletterForm

logger = logging.getLogger(__name__)


# ==================== User Management (Editor only) ====================
@login_required
def list_users(request):
    if getattr(request.user, 'role', '') != 'editor':
        return HttpResponseForbidden("You do not have permission to view users.")
    users = CustomUser.objects.all().order_by('-date_joined')
    return render(request, 'users/index.html', {'users': users})


@login_required
def create_user(request):
    if getattr(request.user, 'role', '') != 'editor':
        return HttpResponseForbidden("You do not have permission to create users.")

    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Set password from UserCreationForm fields
            user.set_password(form.cleaned_data['password1'])
            user.save()
            return redirect('users:list') if False else redirect('/users/')
    else:
        form = CustomUserCreationForm()

    return render(request, 'users/create.html', {'form': form})


# ==================== Journalist Article Management ====================
@login_required
def my_articles(request):
    if getattr(request.user, 'role', '') != 'journalist':
        return HttpResponseForbidden("Only journalists can access their articles.")
    qs = Article.objects.filter(author=request.user).order_by('-created_at')
    return render(request, 'articles/list.html', {'articles': qs})


@login_required
def article_create(request):
    if getattr(request.user, 'role', '') != 'journalist':
        return HttpResponseForbidden("Only journalists can create articles.")
    if request.method == 'POST':
        form = ArticleForm(request.POST, request.FILES)
        # Ensure model validation that relies on author passes
        form.instance.author = request.user
        if form.is_valid():
            article = form.save(commit=False)
            article.is_approved = False
            article.save()
            return redirect('/articles/')
    else:
        form = ArticleForm()
    return render(request, 'articles/form.html', {'form': form, 'mode': 'create'})


@login_required
def article_edit(request, article_id):
    # Editors can edit any article; journalists can edit their own
    if request.user.role not in ('journalist', 'editor') and not request.user.is_superuser:
        return HttpResponseForbidden("You do not have permission to edit articles.")
    article = get_object_or_404(Article, pk=article_id)
    if request.user.role == 'journalist' and article.author_id != request.user.id:
        return HttpResponseForbidden("You can only edit your own articles.")
    if request.method == 'POST':
        form = ArticleForm(request.POST, request.FILES, instance=article)
        if form.is_valid():
            form.save()
            return redirect('/articles/')
    else:
        form = ArticleForm(instance=article)
    return render(request, 'articles/form.html', {'form': form, 'mode': 'edit', 'article': article})


@login_required
def article_delete(request, article_id):
    # Editors can delete any article; journalists can delete their own
    if request.user.role not in ('journalist', 'editor') and not request.user.is_superuser:
        return HttpResponseForbidden("You do not have permission to delete articles.")
    article = get_object_or_404(Article, pk=article_id)
    if request.user.role == 'journalist' and article.author_id != request.user.id:
        return HttpResponseForbidden("You can only delete your own articles.")
    if request.method == 'POST':
        article.delete()
        return redirect('/articles/')
    return render(request, 'articles/confirm_delete.html', {'article': article})


# ==================== Editor: Create Publisher ====================
@login_required
def publisher_create(request):
    if request.user.role != 'editor' and not request.user.is_superuser:
        return HttpResponseForbidden("Only editors can create publishers.")
    if request.method == 'POST':
        form = PublisherForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('/dashboard/')
    else:
        form = PublisherForm()
    return render(request, 'publishers/form.html', {'form': form})


# ==================== Newsletter Management (Editor/Journalist) ====================
@login_required
def newsletters_list(request):
    if request.user.role not in ('journalist', 'editor') and not request.user.is_superuser:
        return HttpResponseForbidden("You do not have permission to view newsletters.")
    if request.user.role == 'editor' or request.user.is_superuser:
        qs = Newsletter.objects.all().select_related('publisher', 'journalist').order_by('-created_at')
    else:
        qs = Newsletter.objects.filter(journalist=request.user).select_related('publisher', 'journalist').order_by('-created_at')
    return render(request, 'newsletters/list.html', {'newsletters': qs})


@login_required
def newsletter_create(request):
    if request.user.role not in ('journalist', 'editor') and not request.user.is_superuser:
        return HttpResponseForbidden("You do not have permission to create newsletters.")
    if request.method == 'POST':
        form = NewsletterForm(request.POST)
        if form.is_valid():
            nl = form.save(commit=False)
            if request.user.role == 'journalist':
                nl.journalist = request.user
            nl.save()
            return redirect('/newsletters/')
    else:
        form = NewsletterForm()
    return render(request, 'newsletters/form.html', {'form': form, 'mode': 'create'})


@login_required
def newsletter_edit(request, newsletter_id):
    if request.user.role not in ('journalist', 'editor') and not request.user.is_superuser:
        return HttpResponseForbidden("You do not have permission to edit newsletters.")
    nl = get_object_or_404(Newsletter, pk=newsletter_id)
    if request.user.role == 'journalist' and nl.journalist_id != request.user.id:
        return HttpResponseForbidden("You can only edit your own newsletters.")
    if request.method == 'POST':
        form = NewsletterForm(request.POST, instance=nl)
        if form.is_valid():
            form.save()
            return redirect('/newsletters/')
    else:
        form = NewsletterForm(instance=nl)
    return render(request, 'newsletters/form.html', {'form': form, 'mode': 'edit', 'newsletter': nl})


@login_required
def newsletter_delete(request, newsletter_id):
    if request.user.role not in ('journalist', 'editor') and not request.user.is_superuser:
        return HttpResponseForbidden("You do not have permission to delete newsletters.")
    nl = get_object_or_404(Newsletter, pk=newsletter_id)
    if request.user.role == 'journalist' and nl.journalist_id != request.user.id:
        return HttpResponseForbidden("You can only delete your own newsletters.")
    if request.method == 'POST':
        nl.delete()
        return redirect('/newsletters/')
    return render(request, 'newsletters/confirm_delete.html', {'newsletter': nl})
# ==================== Permission Classes ====================

class IsReader(permissions.BasePermission):
    """Permission check for Reader role."""
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role == 'reader'


class IsJournalist(permissions.BasePermission):
    """Permission check for Journalist role."""
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role == 'journalist'


class IsEditor(permissions.BasePermission):
    """Permission check for Editor role."""
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role == 'editor'


# ==================== Pagination ====================

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== API ViewSets ====================

class ArticleViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Article model with subscription-based filtering.
    """
    pagination_class = StandardResultsSetPagination
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ArticleDetailSerializer
        return ArticleListSerializer
    
    def get_queryset(self):
        """
        Filter articles based on user role and subscriptions.
        - Readers see approved articles from their subscriptions
        - Journalists see their own articles and approved articles
        - Editors see all articles
        """
        from django.db.models import Q
        user = self.request.user
        
        if not hasattr(user, 'role'):
            return Article.objects.none()
            
        if user.role == 'editor':
            # Editors see all articles
            return Article.objects.all().select_related('author', 'publisher', 'approved_by')
        
        elif user.role == 'journalist':
            # Journalists see their own articles and approved articles
            return Article.objects.filter(
                Q(author=user) | Q(is_approved=True)
            ).select_related('author', 'publisher', 'approved_by')
        
        elif user.role == 'reader':
            # Readers see approved articles from their subscriptions
            # Get publishers and journalists they're subscribed to
            publisher_ids = user.publisher_subscriptions.values_list('id', flat=True)
            journalist_ids = user.journalist_subscriptions.values_list('id', flat=True)
            
            return Article.objects.filter(
                is_approved=True
            ).filter(
                Q(publisher_id__in=publisher_ids) | Q(author_id__in=journalist_ids)
            ).select_related('author', 'publisher', 'approved_by').distinct()
        
        return Article.objects.none()
    
    def create(self, request, *args, **kwargs):
        """Only journalists can create articles."""
        if request.user.role != 'journalist':
            return Response(
                {'detail': 'Only journalists can create articles.'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().create(request, *args, **kwargs)
    
    @action(detail=False, methods=['get'])
    def pending_approval(self, request):
        """Get articles pending approval (editor only)."""
        if not IsEditor().has_permission(request, self):
            return Response(
                {'detail': 'Only editors can view pending articles.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        queryset = Article.objects.filter(is_approved=False).select_related('author', 'publisher')
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve an article (editor only)."""
        if not IsEditor().has_permission(request, self):
            return Response(
                {'detail': 'Only editors can approve articles.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        article = self.get_object()
        
        if article.is_approved:
            return Response(
                {'detail': 'Article is already approved.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        article.is_approved = True
        article.approved_by = request.user
        article.approved_at = timezone.now()
        article.save(update_fields=['is_approved', 'approved_by', 'approved_at'])
        
        serializer = self.get_serializer(article)
        return Response(
            {'detail': 'Article approved successfully.', 'article': serializer.data},
            status=status.HTTP_200_OK
        )


class NewsletterViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Newsletter model.
    """
    pagination_class = StandardResultsSetPagination
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return NewsletterDetailSerializer
        return NewsletterListSerializer
    
    def get_queryset(self):
        """Filter newsletters based on role.
        - Editors: all newsletters
        - Journalists: their own or those under publishers they belong to
        - Readers: newsletters they are subscribed to
        """
        from django.db.models import Q
        user = self.request.user
        if not hasattr(user, 'role'):
            return Newsletter.objects.none()
        if user.role == 'editor':
            return Newsletter.objects.all().select_related('publisher', 'journalist')
        elif user.role == 'journalist':
            publishers = user.employed_at.all()
            return Newsletter.objects.filter(
                Q(journalist=user) | Q(publisher__in=publishers)
            ).select_related('publisher', 'journalist').distinct()
        else:
            return Newsletter.objects.filter(
                subscribers=user
            ).select_related('publisher', 'journalist').distinct()
    
    @action(detail=True, methods=['post'])
    def subscribe(self, request, pk=None):
        """Subscribe to a newsletter."""
        newsletter = self.get_object()
        if request.user not in newsletter.subscribers.all():
            newsletter.subscribers.add(request.user)
            return Response({'detail': 'Subscribed successfully.'}, status=status.HTTP_200_OK)
        return Response({'detail': 'Already subscribed.'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def unsubscribe(self, request, pk=None):
        """Unsubscribe from a newsletter."""
        newsletter = self.get_object()
        if request.user in newsletter.subscribers.all():
            newsletter.subscribers.remove(request.user)
            return Response({'detail': 'Unsubscribed successfully.'}, status=status.HTTP_200_OK)
        return Response({'detail': 'Not subscribed.'}, status=status.HTTP_400_BAD_REQUEST)


class PublisherViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for Publisher model (read-only).
    """
    queryset = Publisher.objects.all()
    serializer_class = PublisherSerializer
    pagination_class = StandardResultsSetPagination
    permission_classes = [permissions.IsAuthenticated]


# ==================== Template Views ====================

@login_required
def article_list(request):
    """Display articles based on user role and subscriptions."""
    from django.db.models import Q
    user = request.user
    
    if not hasattr(user, 'role'):
        articles = Article.objects.none()
    elif user.role == 'reader':
        publisher_ids = user.publisher_subscriptions.values_list('id', flat=True)
        journalist_ids = user.journalist_subscriptions.values_list('id', flat=True)
        articles = Article.objects.filter(
            is_approved=True
        ).filter(
            Q(publisher_id__in=publisher_ids) | Q(author_id__in=journalist_ids)
        ).select_related('author', 'publisher').distinct().order_by('-created_at')
    
    elif user.role == 'journalist':
        articles = Article.objects.filter(
            Q(author=user) | Q(is_approved=True)
        ).select_related('author', 'publisher').order_by('-created_at')
    
    elif user.role == 'editor':
        articles = Article.objects.all().select_related('author', 'publisher').order_by('-created_at')
    
    else:
        articles = Article.objects.none()
    
    context = {
        'articles': articles,
        'user_role': user.role,
    }
    return render(request, 'articles/list.html', context)


@login_required
def article_detail(request, pk):
    """Display article details."""
    article = get_object_or_404(Article, pk=pk)
    
    # Check permissions
    user = request.user
    can_view = False
    
    if user.role == 'editor':
        can_view = True
    elif user.role == 'journalist' and (article.author == user or article.is_approved):
        can_view = True
    elif user.role == 'reader' and article.is_approved:
        # Check if reader is subscribed to publisher or journalist
        if article.publisher and article.publisher in user.publisher_subscriptions.all():
            can_view = True
        elif article.author in user.journalist_subscriptions.all():
            can_view = True
    
    if not can_view:
        return HttpResponseForbidden("You don't have permission to view this article.")
    
    context = {'article': article}
    return render(request, 'articles/detail.html', context)


@login_required
def pending_articles(request):
    """Display pending articles for editors."""
    if request.user.role != 'editor':
        return HttpResponseForbidden("Only editors can view pending articles.")
    
    articles = Article.objects.filter(is_approved=False).select_related('author', 'publisher').order_by('-created_at')
    context = {'articles': articles}
    return render(request, 'articles/pending.html', context)


@login_required
@require_POST
def approve_articles_bulk(request):
    """Approve multiple articles at once (editor only)."""
    if request.user.role != 'editor':
        return HttpResponseForbidden("Only editors can approve articles.")
    ids = request.POST.getlist('article_ids')
    if not ids:
        return redirect('/articles/pending/')
    qs = Article.objects.filter(id__in=ids, is_approved=False)
    now = timezone.now()
    for a in qs:
        a.is_approved = True
        a.approved_by = request.user
        a.approved_at = now
        a.save(update_fields=['is_approved', 'approved_by', 'approved_at'])
    return redirect('/articles/pending/')


@login_required
@require_POST
def approve_article(request, article_id):
    """Approve an article (editor only)."""
    if request.user.role != 'editor':
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    article = get_object_or_404(Article, id=article_id)
    
    if article.is_approved:
        return JsonResponse({'error': 'Article already approved'}, status=400)
    
    article.is_approved = True
    article.approved_by = request.user
    article.approved_at = timezone.now()
    article.save(update_fields=['is_approved', 'approved_by', 'approved_at'])
    # For HTML flows, redirect back
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    return redirect(request.META.get('HTTP_REFERER', '/articles/pending/'))


@login_required
def publisher_list(request):
    """Display list of publishers."""
    publishers = Publisher.objects.prefetch_related('editors', 'journalists').order_by('name')
    context = {'publishers': publishers}
    return render(request, 'publishers/list.html', context)


@login_required
def publisher_detail(request, pk):
    """Display publisher details and manage subscriptions."""
    publisher = get_object_or_404(Publisher, pk=pk)
    
    is_subscribed = (
        request.user.role == 'reader' and
        publisher in request.user.publisher_subscriptions.all()
    )
    
    context = {
        'publisher': publisher,
        'is_subscribed': is_subscribed,
    }
    return render(request, 'publishers/detail.html', context)


@login_required
@require_POST
def subscribe_publisher(request, publisher_id):
    """Subscribe to a publisher."""
    if request.user.role != 'reader':
        return JsonResponse({'error': 'Only readers can subscribe'}, status=403)
    
    publisher = get_object_or_404(Publisher, id=publisher_id)
    
    if publisher not in request.user.publisher_subscriptions.all():
        request.user.publisher_subscriptions.add(publisher)
        return JsonResponse({'success': True, 'message': 'Subscribed successfully'})
    
    return JsonResponse({'error': 'Already subscribed'}, status=400)


@login_required
@require_POST
def unsubscribe_publisher(request, publisher_id):
    """Unsubscribe from a publisher."""
    publisher = get_object_or_404(Publisher, id=publisher_id)
    
    if publisher in request.user.publisher_subscriptions.all():
        request.user.publisher_subscriptions.remove(publisher)
        return JsonResponse({'success': True, 'message': 'Unsubscribed successfully'})
    
    return JsonResponse({'error': 'Not subscribed'}, status=400)
