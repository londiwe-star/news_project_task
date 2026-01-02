"""
Django signals for automated email and social media notifications.
"""
import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mass_mail
from django.utils.html import strip_tags
from django.template.loader import render_to_string
import requests
from .models import Article

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Article)
def send_article_notification(sender, instance, created, update_fields, **kwargs):
    """
    Signal handler to send email and post to X when article is approved.
    """
    # Only trigger on approval (is_approved changed from False to True)
    if not created and update_fields and 'is_approved' in update_fields and instance.is_approved:
        try:
            # Send email notifications
            send_email_notifications(instance)
            
            # Post to X (Twitter)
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
    
    if not all([settings.TWITTER_BEARER_TOKEN]):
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
        
        if response.status_code == 201:
            logger.info(f"Tweet posted successfully for article '{article.title}'")
        else:
            logger.warning(f"Failed to post tweet. Status: {response.status_code}, Response: {response.text}")
    
    except requests.exceptions.RequestException as e:
        logger.error(f"Request error while posting to Twitter: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error posting to Twitter: {str(e)}")
