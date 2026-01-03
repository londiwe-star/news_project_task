from django.test import TestCase
from rest_framework.test import APIClient
from django.utils import timezone

from news_app.models import CustomUser, Publisher, Article


class ReaderSubscriptionAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Users
        self.editor = CustomUser.objects.create_user(
            username='editor_api', email='editor@example.com', password='EditorPass123!'
        )
        self.editor.role = 'editor'
        self.editor.is_staff = True
        self.editor.save()

        self.journalist1 = CustomUser.objects.create_user(
            username='journ1', email='journ1@example.com', password='JournPass123!'
        )
        self.journalist1.role = 'journalist'
        self.journalist1.save()

        self.journalist2 = CustomUser.objects.create_user(
            username='journ2', email='journ2@example.com', password='JournPass123!'
        )
        self.journalist2.role = 'journalist'
        self.journalist2.save()

        self.reader = CustomUser.objects.create_user(
            username='reader_api', email='reader@example.com', password='ReaderPass123!'
        )
        self.reader.role = 'reader'
        self.reader.save()

        # Publisher
        self.pub_a = Publisher.objects.create(name='Publisher A', description='Pub A')
        self.pub_b = Publisher.objects.create(name='Publisher B', description='Pub B')

        # Employ journalists for validation when publisher is set
        self.pub_a.journalists.add(self.journalist1)
        self.pub_b.journalists.add(self.journalist2)

        # Articles
        # Approved, from Publisher A by Journalist1 -> should appear when reader subscribes to Publisher A
        self.art_pubA_approved = Article.objects.create(
            title='PubA Approved',
            content='content',
            author=self.journalist1,
            publisher=self.pub_a,
            is_approved=True,
            approved_by=self.editor,
            approved_at=timezone.now(),
        )
        # Pending, from Publisher A -> should not appear
        self.art_pubA_pending = Article.objects.create(
            title='PubA Pending',
            content='content',
            author=self.journalist1,
            publisher=self.pub_a,
            is_approved=False,
        )
        # Approved by Journalist2, independent (no publisher) -> should appear when reader subscribes to journalist2
        self.art_indep_j2_approved = Article.objects.create(
            title='J2 Independent Approved',
            content='content',
            author=self.journalist2,
            is_approved=True,
            approved_by=self.editor,
            approved_at=timezone.now(),
        )
        # Approved in Publisher B by Journalist2 -> to ensure no leakage when not subscribed
        self.art_pubB_approved = Article.objects.create(
            title='PubB Approved',
            content='content',
            author=self.journalist2,
            publisher=self.pub_b,
            is_approved=True,
            approved_by=self.editor,
            approved_at=timezone.now(),
        )

    def _get_titles(self, data):
        return sorted([item.get('title') for item in data])

    def test_reader_sees_only_subscribed_publisher_articles(self):
        # Subscribe reader to Publisher A
        self.reader.publisher_subscriptions.add(self.pub_a)
        self.client.force_authenticate(user=self.reader)

        resp = self.client.get('/api/articles/')
        self.assertEqual(resp.status_code, 200)
        titles = self._get_titles(resp.json())

        # Should see approved article from Publisher A
        self.assertIn('PubA Approved', titles)
        # Should not see pending from Publisher A
        self.assertNotIn('PubA Pending', titles)
        # Should not see approved from Publisher B (not subscribed)
        self.assertNotIn('PubB Approved', titles)
        # Should not see independent journalist2 article (not subscribed to j2)
        self.assertNotIn('J2 Independent Approved', titles)

    def test_reader_sees_only_subscribed_journalist_articles(self):
        # Subscribe reader to Journalist2
        self.reader.journalist_subscriptions.add(self.journalist2)
        self.client.force_authenticate(user=self.reader)

        resp = self.client.get('/api/articles/')
        self.assertEqual(resp.status_code, 200)
        titles = self._get_titles(resp.json())

        # Should see approved independent article by journalist2
        self.assertIn('J2 Independent Approved', titles)
        # Should see approved from Publisher B by journalist2 as well
        self.assertIn('PubB Approved', titles)
        # Should not see Publisher A items (not subscribed to pub A or journalist1)
        self.assertNotIn('PubA Approved', titles)
        self.assertNotIn('PubA Pending', titles)

    def test_reader_with_both_subscriptions_sees_union(self):
        self.reader.publisher_subscriptions.add(self.pub_a)
        self.reader.journalist_subscriptions.add(self.journalist2)
        self.client.force_authenticate(user=self.reader)

        resp = self.client.get('/api/articles/')
        self.assertEqual(resp.status_code, 200)
        titles = self._get_titles(resp.json())

        # Should include approved from PubA and approved by journalist2 (both independent and PubB)
        self.assertIn('PubA Approved', titles)
        self.assertIn('J2 Independent Approved', titles)
        self.assertIn('PubB Approved', titles)
        # Still must not include pending
        self.assertNotIn('PubA Pending', titles)
