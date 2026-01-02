"""
Models for the news application including custom user, articles, publishers, and newsletters.
"""
from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.core.exceptions import ValidationError


class CustomUser(AbstractUser):
    """
    Custom user model with role-based fields for journalists and readers.
    """
    ROLE_CHOICES = (
        ('reader', 'Reader'),
        ('journalist', 'Journalist'),
        ('editor', 'Editor'),
    )
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='reader')
    
    # Fields for readers
    publisher_subscriptions = models.ManyToManyField(
        'Publisher',
        related_name='subscriber_readers',
        blank=True,
        help_text="Publications this reader is subscribed to"
    )
    journalist_subscriptions = models.ManyToManyField(
        'self',
        symmetrical=False,
        related_name='subscribed_readers',
        blank=True,
        help_text="Individual journalists this reader is subscribed to"
    )
    
    # Fields for journalists
    published_articles = models.ManyToManyField(
        'Article',
        related_name='journalist_authors',
        blank=True,
        help_text="Articles independently published by this journalist"
    )
    published_newsletters = models.ManyToManyField(
        'Newsletter',
        related_name='journalist_publishers',
        blank=True,
        help_text="Newsletters independently published by this journalist"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['role', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"
    
    def save(self, *args, **kwargs):
        """Override save to ensure role-specific fields are properly set."""
        super().save(*args, **kwargs)
        
        # Assign user to appropriate group based on role
        group, created = Group.objects.get_or_create(name=self.get_role_display())
        self.groups.set([group])


class Publisher(models.Model):
    """
    Model representing a news publication/publisher.
    """
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    editors = models.ManyToManyField(
        CustomUser,
        related_name='managed_publishers',
        limit_choices_to={'role': 'editor'}
    )
    journalists = models.ManyToManyField(
        CustomUser,
        related_name='employed_at',
        limit_choices_to={'role': 'journalist'}
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Article(models.Model):
    """
    Model representing a news article that can be published by publishers or journalists.
    """
    title = models.CharField(max_length=255)
    content = models.TextField()
    author = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='authored_articles',
        limit_choices_to={'role': 'journalist'}
    )
    publisher = models.ForeignKey(
        Publisher,
        on_delete=models.CASCADE,
        related_name='articles',
        null=True,
        blank=True
    )
    is_approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_articles',
        limit_choices_to={'role': 'editor'}
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    featured_image = models.ImageField(upload_to='articles/', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_approved', '-created_at']),
            models.Index(fields=['publisher', 'is_approved']),
        ]
    
    def __str__(self):
        return self.title
    
    def clean(self):
        """Validate article data."""
        if self.author.role != 'journalist':
            raise ValidationError("Only journalists can be article authors.")
        if self.publisher and self.publisher not in self.author.employed_at.all():
            raise ValidationError("Author must be employed by the publisher.")


class Newsletter(models.Model):
    """
    Model representing newsletters published by publishers or journalists.
    """
    title = models.CharField(max_length=255)
    description = models.TextField()
    publisher = models.ForeignKey(
        Publisher,
        on_delete=models.CASCADE,
        related_name='newsletters',
        null=True,
        blank=True
    )
    journalist = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='authored_newsletters',
        null=True,
        blank=True,
        limit_choices_to={'role': 'journalist'}
    )
    subscribers = models.ManyToManyField(
        CustomUser,
        related_name='subscribed_newsletters',
        limit_choices_to={'role': 'reader'}
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title
    
    def clean(self):
        """Validate newsletter data."""
        if not self.publisher and not self.journalist:
            raise ValidationError("Newsletter must be associated with either a publisher or journalist.")
        if self.journalist and self.journalist.role != 'journalist':
            raise ValidationError("Journalist must have journalist role.")
