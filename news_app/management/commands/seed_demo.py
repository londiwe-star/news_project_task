from django.core.management.base import BaseCommand
from django.utils import timezone
from news_app.models import CustomUser, Publisher, Article, Newsletter

class Command(BaseCommand):
    help = "Seed demo data: users, publishers, articles, newsletters, subscriptions"

    def handle(self, *args, **options):
        # Users
        editor, _ = CustomUser.objects.get_or_create(username='editor1', defaults={
            'email': 'editor1@example.com', 'first_name': 'Ed', 'last_name': 'Itor'
        })
        editor.role = 'editor'
        editor.is_staff = True
        editor.set_password('EditorPass123!')
        editor.save()

        journalist, _ = CustomUser.objects.get_or_create(username='journalist1', defaults={
            'email': 'journalist1@example.com', 'first_name': 'Jo', 'last_name': 'Urnalist'
        })
        journalist.role = 'journalist'
        journalist.set_password('JournalistPass123!')
        journalist.save()

        reader, _ = CustomUser.objects.get_or_create(username='reader1', defaults={
            'email': 'reader1@example.com', 'first_name': 'Rea', 'last_name': 'Der'
        })
        reader.role = 'reader'
        reader.set_password('ReaderPass123!')
        reader.save()

        # Publishers
        pub_a, _ = Publisher.objects.get_or_create(name='Publisher A', defaults={'description': 'Leading source A'})
        pub_b, _ = Publisher.objects.get_or_create(name='Publisher B', defaults={'description': 'Leading source B'})
        pub_a.journalists.add(journalist)
        pub_b.journalists.add(journalist)
        pub_a.editors.add(editor)
        pub_b.editors.add(editor)

        # Articles
        a1, _ = Article.objects.get_or_create(title='Approved from A', defaults={
            'content': 'Article content A approved',
            'author': journalist,
            'publisher': pub_a,
            'is_approved': True,
            'approved_by': editor,
            'approved_at': timezone.now(),
        })
        a2, _ = Article.objects.get_or_create(title='Pending from A', defaults={
            'content': 'Article content A pending',
            'author': journalist,
            'publisher': pub_a,
            'is_approved': False,
        })
        a3, _ = Article.objects.get_or_create(title='Independent Approved', defaults={
            'content': 'Independent approved content',
            'author': journalist,
            'is_approved': True,
            'approved_by': editor,
            'approved_at': timezone.now(),
        })

        # Newsletters
        nl_pub, _ = Newsletter.objects.get_or_create(title='Publisher A Weekly', defaults={
            'description': 'Weekly round-up',
            'publisher': pub_a,
        })
        nl_jou, _ = Newsletter.objects.get_or_create(title='Journalist Insights', defaults={
            'description': 'Insights by journalist1',
            'journalist': journalist,
        })

        # Reader subscriptions
        reader.publisher_subscriptions.add(pub_a)
        reader.journalist_subscriptions.add(journalist)
        nl_pub.subscribers.add(reader)
        nl_jou.subscribers.add(reader)

        self.stdout.write(self.style.SUCCESS('Demo data seeded.'))
