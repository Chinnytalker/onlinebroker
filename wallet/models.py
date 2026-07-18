"""Virtual wallet and immutable ledger.

Every account has exactly one :class:`Wallet` holding a *virtual* cash balance.
All balance changes flow through :class:`LedgerEntry` rows, which form an
append-only audit trail -- nothing is ever edited or deleted, so the history of
how a balance reached its current value is always reconstructable. This mirrors
how real brokerages keep a double-checkable transaction log, but with money
that is entirely simulated.
"""

from decimal import Decimal

from django.conf import settings
from django.db import models

TWO_PLACES = Decimal('0.01')


class EntryType(models.TextChoices):
    SIGNUP_BONUS = 'signup_bonus', 'Signup bonus'
    ADMIN_CREDIT = 'admin_credit', 'Admin credit'
    ADMIN_DEBIT = 'admin_debit', 'Admin debit'
    TRADE_BUY = 'trade_buy', 'Trade buy'
    TRADE_SELL = 'trade_sell', 'Trade sell'
    COMMISSION = 'commission', 'Commission'


class Wallet(models.Model):
    """A single trader's virtual cash account."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wallet',
    )
    balance = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    currency = models.CharField(max_length=8, default=settings.PLATFORM_CURRENCY)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.user.display_name}: {self.currency} {self.balance:,.2f}'


class LedgerEntry(models.Model):
    """An append-only record of one balance change.

    ``amount`` is signed: positive for credits, negative for debits. The
    ``balance_after`` snapshot lets any single row be verified without replaying
    the whole ledger.
    """

    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='entries')
    entry_type = models.CharField(max_length=24, choices=EntryType.choices)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    balance_after = models.DecimalField(max_digits=18, decimal_places=2)
    description = models.CharField(max_length=255, blank=True)

    # Free-form pointer to the thing that caused this entry (e.g. an order id).
    reference = models.CharField(max_length=64, blank=True)

    # Populated when a staff member manually adjusts a balance.
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ledger_adjustments',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name_plural = 'ledger entries'

    def __str__(self):
        sign = '+' if self.amount >= 0 else ''
        return f'{self.get_entry_type_display()}: {sign}{self.amount:,.2f}'

    @property
    def is_credit(self):
        return self.amount >= 0
