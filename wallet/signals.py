"""Provision an (empty) wallet for every new user.

New accounts open with a **zero** balance. Funding is done manually by staff
from the admin (Wallets -> Adjust balance), so instructors decide exactly how
much virtual money each trader starts with.
"""

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Wallet


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_wallet_for_new_user(sender, instance, created, **kwargs):
    if created:
        currency = getattr(instance, 'preferred_currency', None) or settings.PLATFORM_CURRENCY
        Wallet.objects.get_or_create(user=instance, defaults={'currency': currency})
