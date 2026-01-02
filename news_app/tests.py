"""
Comprehensive unit tests for the news application API.
"""
from django.test import TestCase
from django.contrib.auth.models import Group, Permission
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase
from rest_framework import status
import json

from .models import CustomUser, Publisher, Article, Newsletter


class CustomUserSetupMixin:
    """Mixin to setup test users and groups."""
    
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        
        # Create groups
        cls.reader_group, _ = Group.objects.get_or_create(name='Reader')
        cls.journalist_group, _ = Group.objects.get_or_create(name='Journalist')
        cls.editor_group, _ = Group.objects.get_or_create(name='Editor')
    
    def create_user(self, username, role, password='testpass123'):
        """Helper to create a user with a specific role."""
        user = CustomUser.objects.create_user(
            username=username,
            email=f'{username}@test.com',
            password=password,
            role=role,
            first_name=username.capitalize(),
            last_name='User'
        )
        return user


class ArticleAPITestCase(CustomUserSetupMixin, APITestCase):
    """Test cases for Article API endpoints."""
    
    def setUp(self):
        """Set up test data."""
        self.client = APIClient()
        
        # Create users
        self.reader = self.create_user('reader1', 'reader')
        self.journalist = self.create_user('journalist1', 'journalist')
        self.editor = self.create_user('editor1', 'editor')
        
        # Create publisher
        self.publisher = Publisher.objects.create(
            name='Test News Weekly',
            description='A test news publication',
            website='https://testnews.com'
        )
        self.publisher.editors.add(self.editor)
        self.publisher.journalists.add(self.journalist)
        
        # Create articles
        self.approved_article = Article.objects.create(
            title='Approved Article',
            content='This is an approved article',
            author=self.journalist,
            publisher=self.publisher,
            is_approved=True,
            approved_by=self.editor
        )
        
        self.pending_article = Article.objects.create(
            title='Pending Article',
            content='This is a pending article',
            author=self.journalist,
            publisher=self.publisher,
            is_approved=False
        )
    
    def test_reader_sees_only_subscribed_articles(self):
        """Test that readers see only articles from their subscriptions."""
        # Reader not subscribed - should see no articles
        self.client.force_authenticate(user=self.reader)
        response = self.client.get(reverse('article-list'), format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results'], [])
        
        # Subscribe reader to publisher
        self.reader.publisher_subscriptions.add(self.publisher)
        
        # Now reader should see the approved article
        response = self.client.get(reverse('article-list'), format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['title'], 'Approved Article')
    
    def test_reader_cannot_see_unapproved_articles(self):
        """Test that readers cannot see unapproved articles."""
        self.reader.publisher_subscriptions.add(self.publisher)
        self.client.force_authenticate(user=self.reader)
        
        response = self.client.get(reverse('article-list'), format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Should only see approved articles
        for article in response.data['results']:
            self.assertTrue(article['is_approved'])
    
    def test_journalist_sees_own_and_approved_articles(self):
        """Test that journalists see their own articles and approved articles."""
        self.client.force_authenticate(user=self.journalist)
        
        response = self.client.get(reverse('article-list'), format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Should see both their own articles
        titles = [article['title'] for article in response.data['results']]
        self.assertIn('Approved Article', titles)
        self.assertIn('Pending Article', titles)
    
    def test_editor_sees_all_articles(self):
        """Test that editors can see all articles."""
        self.client.force_authenticate(user=self.editor)
        
        response = self.client.get(reverse('article-list'), format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Should see all articles
        self.assertEqual(len(response.data['results']), 2)
    
    def test_journalist_can_create_article(self):
        """Test that journalists can create articles."""
        self.client.force_authenticate(user=self.journalist)
        
        data = {
            'title': 'New Article',
            'content': 'Article content',
            'publisher': self.publisher.id,
        }
        
        response = self.client.post(reverse('article-list'), data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Article.objects.filter(title='New Article').count(), 1)
    
    def test_reader_cannot_create_article(self):
        """Test that readers cannot create articles."""
        self.client.force_authenticate(user=self.reader)
        
        data = {
            'title': 'Reader Article',
            'content': 'Content',
            'publisher': self.publisher.id,
        }
        
        response = self.client.post(reverse('article-list'), data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_editor_can_approve_article(self):
        """Test that editors can approve articles."""
        self.client.force_authenticate(user=self.editor)
        
        response = self.client.post(
            reverse('article-approve', kwargs={'pk': self.pending_article.id}),
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pending_article.refresh_from_db()
        self.assertTrue(self.pending_article.is_approved)
        self.assertEqual(self.pending_article.approved_by, self.editor)
    
    def test_journalist_cannot_approve_article(self):
        """Test that journalists cannot approve articles."""
        self.client.force_authenticate(user=self.journalist)
        
        response = self.client.post(
            reverse('article-approve', kwargs={'pk': self.pending_article.id}),
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_pending_approval_endpoint_editor_only(self):
        """Test that pending_approval endpoint is editor-only."""
        # Reader should not access
        self.client.force_authenticate(user=self.reader)
        response = self.client.get(reverse('article-pending-approval'), format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        
        # Editor should access
        self.client.force_authenticate(user=self.editor)
        response = self.client.get(reverse('article-pending-approval'), format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['title'], 'Pending Article')


class NewsletterAPITestCase(CustomUserSetupMixin, APITestCase):
    """Test cases for Newsletter API endpoints."""
    
    def setUp(self):
        """Set up test data."""
        self.client = APIClient()
        
        # Create users
        self.reader = self.create_user('reader2', 'reader')
        self.journalist = self.create_user('journalist2', 'journalist')
        
        # Create newsletter
        self.newsletter = Newsletter.objects.create(
            title='Weekly Digest',
            description='A weekly digest of news',
            journalist=self.journalist
        )
        self.newsletter.subscribers.add(self.reader)
    
    def test_reader_can_subscribe_to_newsletter(self):
        """Test that readers can subscribe to newsletters."""
        new_newsletter = Newsletter.objects.create(
            title='Tech News',
            description='Tech news digest',
            journalist=self.journalist
        )
        
        self.client.force_authenticate(user=self.reader)
        response = self.client.post(
            reverse('newsletter-subscribe', kwargs={'pk': new_newsletter.id}),
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(self.reader, new_newsletter.subscribers.all())
    
    def test_reader_can_unsubscribe_from_newsletter(self):
        """Test that readers can unsubscribe from newsletters."""
        self.client.force_authenticate(user=self.reader)
        response = self.client.post(
            reverse('newsletter-unsubscribe', kwargs={'pk': self.newsletter.id}),
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn(self.reader, self.newsletter.subscribers.all())


class PublisherAPITestCase(CustomUserSetupMixin, APITestCase):
    """Test cases for Publisher API endpoints."""
    
    def setUp(self):
        """Set up test data."""
        self.client = APIClient()
        
        # Create users
        self.reader = self.create_user('reader3', 'reader')
        self.editor = self.create_user('editor2', 'editor')
        
        # Create publisher
        self.publisher = Publisher.objects.create(
            name='Global News Network',
            description='A global news source',
            website='https://globalnews.com'
        )
        self.publisher.editors.add(self.editor)
    
    def test_reader_can_list_publishers(self):
        """Test that readers can list publishers."""
        self.client.force_authenticate(user=self.reader)
        response = self.client.get(reverse('publisher-list'), format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['name'], 'Global News Network')
    
    def test_unauthenticated_user_cannot_access_api(self):
        """Test that unauthenticated users cannot access the API."""
        response = self.client.get(reverse('article-list'), format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PermissionsTestCase(CustomUserSetupMixin, TestCase):
    """Test cases for user role and permission assignments."""
    
    def test_user_assigned_correct_group_on_creation(self):
        """Test that users are assigned to the correct group based on role."""
        reader = self.create_user('test_reader', 'reader')
        self.assertIn(self.reader_group, reader.groups.all())
        
        journalist = self.create_user('test_journalist', 'journalist')
        self.assertIn(self.journalist_group, journalist.groups.all())
        
        editor = self.create_user('test_editor', 'editor')
        self.assertIn(self.editor_group, editor.groups.all())
    
    def test_journalist_fields_none_for_reader(self):
        """Test that journalist-specific fields are None for readers."""
        reader = self.create_user('field_reader', 'reader')
        # These should be empty Many-to-Many relationships
        self.assertEqual(reader.published_articles.count(), 0)
        self.assertEqual(reader.published_newsletters.count(), 0)
    
    def test_reader_fields_none_for_journalist(self):
        """Test that reader-specific fields are None for journalists."""
        journalist = self.create_user('field_journalist', 'journalist')
        # These should be empty Many-to-Many relationships
        self.assertEqual(journalist.publisher_subscriptions.count(), 0)
        self.assertEqual(journalist.journalist_subscriptions.count(), 0)
