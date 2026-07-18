"""Orders and positions for the paper-trading engine."""

from decimal import Decimal

from django.conf import settings
from django.db import models

from markets.models import Instrument


class OrderSide(models.TextChoices):
    BUY = 'buy', 'Buy'
    SELL = 'sell', 'Sell'


class OrderType(models.TextChoices):
    MARKET = 'market', 'Market'


class OrderStatus(models.TextChoices):
    FILLED = 'filled', 'Filled'
    REJECTED = 'rejected', 'Rejected'


class Order(models.Model):
    """A single buy/sell instruction. Market orders fill immediately."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')
    instrument = models.ForeignKey(Instrument, on_delete=models.PROTECT, related_name='orders')

    side = models.CharField(max_length=4, choices=OrderSide.choices)
    order_type = models.CharField(max_length=8, choices=OrderType.choices, default=OrderType.MARKET)
    quantity = models.DecimalField(max_digits=18, decimal_places=8)

    # Execution details (populated on fill).
    fill_price = models.DecimalField(max_digits=18, decimal_places=6, null=True, blank=True)
    notional = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    commission = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    realized_pnl = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))

    status = models.CharField(max_length=8, choices=OrderStatus.choices, default=OrderStatus.FILLED)
    status_reason = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_side_display()} {self.quantity} {self.instrument.symbol}'


class Position(models.Model):
    """A trader's net holding in one instrument.

    ``quantity`` of zero means the position is flat but the row is kept so
    accumulated realized P&L survives round-trips.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='positions')
    instrument = models.ForeignKey(Instrument, on_delete=models.PROTECT, related_name='positions')

    quantity = models.DecimalField(max_digits=18, decimal_places=8, default=Decimal('0'))
    avg_price = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal('0'))
    realized_pnl = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['instrument__symbol']
        constraints = [
            models.UniqueConstraint(fields=['user', 'instrument'], name='unique_user_instrument'),
        ]

    def __str__(self):
        return f'{self.user.display_name}: {self.quantity} {self.instrument.symbol}'

    @property
    def is_open(self) -> bool:
        return self.quantity > 0

    @property
    def cost_basis(self) -> Decimal:
        return (self.quantity * self.avg_price).quantize(Decimal('0.01'))

    @property
    def market_value(self) -> Decimal:
        return (self.quantity * self.instrument.price).quantize(Decimal('0.01'))

    @property
    def unrealized_pnl(self) -> Decimal:
        return (self.market_value - self.cost_basis).quantize(Decimal('0.01'))

    @property
    def unrealized_pnl_pct(self) -> Decimal:
        basis = self.cost_basis
        if not basis:
            return Decimal('0.00')
        return (self.unrealized_pnl / basis * Decimal('100')).quantize(Decimal('0.01'))
