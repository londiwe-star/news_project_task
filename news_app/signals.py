"""
Django signals for automated role/group setup and notifications.
"""
import logging
import requests
from django.db.models.signals import post_save, pre_save, post_migrate
from django.dispatch import receiver
from django.core.mail import send_mass_mail
from django.utils.html import strip_tags
from django.template.loader import render_to_string
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from .models import Article, Newsletter

logger = logging.getLogger(__name__)

@receiver(post_migrate)
def ensure_role_groups(sender, **kwargs):
    """Create role-based groups and assign model permissions per requirements."""
    try:
        # Content types
        ct_article = ContentType.objects.get_for_model(Article)
        ct_newsletter = ContentType.objects.get_for_model(Newsletter)

        # Permissions by codename pattern
        def perms_for(ct, actions):
            codenames = [f"{action}_{ct.model}" for action in actions]
            return list(Permission.objects.filter(content_type=ct, codename__in=codenames))

        # Reader: view only
        reader_group, _ = Group.objects.get_or_create(name='Reader')
        reader_perms = perms_for(ct_article, ['view']) + perms_for(ct_newsletter, ['view'])
        reader_group.permissions.set(reader_perms)

        # Journalist: CRUD
        journ_group, _ = Group.objects.get_or_create(name='Journalist')
        journ_perms = perms_for(ct_article, ['add', 'view', 'change', 'delete']) + \
                      perms_for(ct_newsletter, ['add', 'view', 'change', 'delete'])
        journ_group.permissions.set(journ_perms)

        # Editor: view, change, delete
        editor_group, _ = Group.objects.get_or_create(name='Editor')
        editor_perms = perms_for(ct_article, ['view', 'change', 'delete']) + \
                       perms_for(ct_newsletter, ['view', 'change', 'delete'])
        editor_group.permissions.set(editor_perms)

        logger.info("Role groups and permissions ensured.")
    except Exception as e:
        logger.error(f"Error ensuring role groups/permissions: {e}")


@receiver(pre_save, sender=Article)
def stash_previous_approval(sender, instance, **kwargs):
    """Store previous approval state on the instance for transition detection."""
    if instance.pk:
        try:
            prev = Article.objects.only('is_approved').get(pk=instance.pk)
            instance._was_approved = prev.is_approved
        except Article.DoesNotExist:
            instance._was_approved = False
    else:
        instance._was_approved = False


@receiver(post_save, sender=Article)
def send_article_notification(sender, instance, created, **kwargs):
    """Notify on approval transition (False -> True)."""
    approved_now = bool(instance.is_approved)
    approved_before = bool(getattr(instance, '_was_approved', False))
    if not created and approved_now and not approved_before:
        try:
            send_email_notifications(instance)
            post_to_twitter(instance)
            logger.info(f"Article '{instance.title}' notifications sent successfully.")
        except Exception as e:
            logger.error(f"Error sending notifications for article '{instance.title}': {str(e)}")


def send_email_notifications(article):
    """
    Send email notifications to subscribers.
    """
    from django.conf import settings
    
    # Get subscribers for publisher and author
    recipients = set()
    
    if article.publisher:
        # Get readers subscribed to this publisher
        publisher_subscribers = article.publisher.subscriber_readers.values_list('email', flat=True)
        recipients.update(publisher_subscribers)
    
    # Get readers subscribed to the journalist/author
    author_subscribers = article.author.subscribed_readers.values_list('email', flat=True)
    recipients.update(author_subscribers)
    
    if not recipients:
        logger.info(f"No subscribers found for article '{article.title}'")
        return
    
    # Prepare email content
    context = {
        'article': article,
        'author_name': article.author.get_full_name() or article.author.username,
        'publisher_name': article.publisher.name if article.publisher else 'Independent Journalist',
    }
    
    html_message = render_to_string('article_notification.html', context)
    text_message = strip_tags(html_message)
    
    subject = f"New Article: {article.title}"
    
    # Create email tuples
    messages = [
        (subject, text_message, settings.DEFAULT_FROM_EMAIL, [email])
        for email in recipients
    ]
    
    # Send emails
    if messages:
        send_mass_mail(messages, fail_silently=False)
        logger.info(f"Email notifications sent to {len(recipients)} subscribers.")


def post_to_twitter(article):
    """
    Post approved article to X (Twitter) account.
    """
    from django.conf import settings
    
    if not getattr(settings, 'TWITTER_BEARER_TOKEN', None):
        logger.warning("Twitter API credentials not configured. Skipping tweet.")
        return
    
    try:
        # Prepare tweet content
        author_name = article.author.get_full_name() or article.author.username
        publisher_name = article.publisher.name if article.publisher else "Independent"
        
        tweet_text = f"📰 New Article: {article.title}\n\nBy: {author_name}\nSource: {publisher_name}\n\nRead more on our platform!"
        
        # Truncate if necessary (Twitter has 280 character limit)
        if len(tweet_text) > 280:
            tweet_text = tweet_text[:277] + "..."
        
        # Post to Twitter API v2
        headers = {
            "Authorization": f"Bearer {settings.TWITTER_BEARER_TOKEN}",
            "Content-Type": "application/json",
        }
        
        payload = {"text": tweet_text}
        
        response = requests.post(
            "https://api.twitter.com/2/tweets",
            headers=headers,
            json=payload,
            timeout=10
        )
        
        if response.status_code in (200, 201):
            logger.info(f"Tweet posted successfully for article '{article.title}'")
        else:
            logger.warning(f"Failed to post tweet. Status: {response.status_code}, Response: {response.text}")
    
    except requests.exceptions.RequestException as e:
        logger.error(f"Request error while posting to Twitter: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error posting to Twitter: {str(e)}")
