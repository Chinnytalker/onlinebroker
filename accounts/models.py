"""User accounts for the paper-trading platform.

The user model extends Django's ``AbstractUser`` so we keep the familiar
username/password authentication while adding the profile fields a trading
platform needs (contact details, KYC-style verification flag, account tier).
No sensitive real-world identity data is required -- this is a simulated
environment for teaching.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class AccountTier(models.TextChoices):
    """Cosmetic account levels, mirroring how real brokers segment clients."""

    STARTER = 'starter', 'Starter'
    SILVER = 'silver', 'Silver'
    GOLD = 'gold', 'Gold'
    PLATINUM = 'platinum', 'Platinum'


class User(AbstractUser):
    """A trader on the platform."""

    email = models.EmailField('email address', unique=True)
    phone = models.CharField(max_length=32, blank=True)
    country = models.CharField(max_length=64, blank=True)

    # A demo "verified" flag so instructors can model KYC gating without any
    # real identity checks taking place.
    is_verified = models.BooleanField(
        default=False,
        help_text='Marks the account as verified for demonstration purposes.',
    )
    account_tier = models.CharField(
        max_length=16,
        choices=AccountTier.choices,
        default=AccountTier.STARTER,
    )

    # Display preferences.
    preferred_currency = models.CharField(max_length=8, default='USD')
    preferred_language = models.CharField(max_length=8, default='en')

    created_at = models.DateTimeField(auto_now_add=True)

    # Log in with email address; username is still kept for admin/display.
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_full_name() or self.username} <{self.email}>'

    @property
    def display_name(self):
        return self.get_full_name() or self.username
