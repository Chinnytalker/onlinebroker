"""Support chat: one thread per user, with messages from the trader or staff."""

from django.conf import settings
from django.db import models
from django.utils import timezone


class SupportThread(models.Model):
    """A single conversation between a trader and the support team."""

    class Status(models.TextChoices):
        OPEN = 'open', 'Open'
        CLOSED = 'closed', 'Closed'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='support_thread',
    )
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.OPEN)

    # Last time each side viewed the conversation, used for unread counts.
    user_last_seen = models.DateTimeField(null=True, blank=True)
    staff_last_seen = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'Support: {self.user.display_name}'

    def unread_for_user(self) -> int:
        qs = self.messages.filter(is_staff_reply=True)
        if self.user_last_seen:
            qs = qs.filter(created_at__gt=self.user_last_seen)
        return qs.count()

    def unread_for_staff(self) -> int:
        qs = self.messages.filter(is_staff_reply=False)
        if self.staff_last_seen:
            qs = qs.filter(created_at__gt=self.staff_last_seen)
        return qs.count()

    def touch(self):
        """Bump ``updated_at`` (called when a new message arrives)."""
        self.updated_at = timezone.now()
        self.save(update_fields=['updated_at'])


class SupportMessage(models.Model):
    """One message in a support thread."""

    thread = models.ForeignKey(SupportThread, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='support_messages',
    )
    is_staff_reply = models.BooleanField(default=False)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        who = 'Staff' if self.is_staff_reply else 'User'
        return f'{who}: {self.body[:40]}'
