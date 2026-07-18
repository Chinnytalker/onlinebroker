"""Tradable instruments and their price history."""

from decimal import Decimal

from django.db import models
from django.utils import timezone


class AssetClass(models.TextChoices):
    CRYPTO = 'crypto', 'Cryptocurrency'
    STOCK = 'stock', 'Stock'
    FOREX = 'forex', 'Forex'
    COMMODITY = 'commodity', 'Commodity'
    INDEX = 'index', 'Index'


class Instrument(models.Model):
    """A single tradable symbol (e.g. BTC, AAPL, EUR/USD)."""

    symbol = models.CharField(max_length=24, unique=True)
    name = models.CharField(max_length=120)
    asset_class = models.CharField(max_length=16, choices=AssetClass.choices)

    # Identifier used by the live data provider (e.g. CoinGecko coin id).
    external_id = models.CharField(
        max_length=64, blank=True,
        help_text='Provider id used for live pricing (e.g. CoinGecko "bitcoin").',
    )

    # Seed/reference price; also the anchor for the simulated feed and the
    # fallback when no live price is available.
    base_price = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal('1.00'))

    # Denormalised latest values, refreshed by the price service.
    current_price = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal('0.00'))
    previous_close = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal('0.00'))
    price_updated_at = models.DateTimeField(null=True, blank=True)

    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=100)

    class Meta:
        ordering = ['sort_order', 'symbol']

    def __str__(self):
        return f'{self.symbol}: {self.name}'

    @property
    def price(self) -> Decimal:
        """Current price, falling back to the seed price if never refreshed."""
        return self.current_price or self.base_price

    @property
    def change_24h_pct(self) -> Decimal:
        prev = self.previous_close or self.base_price
        if not prev:
            return Decimal('0')
        return ((self.price - prev) / prev * Decimal('100')).quantize(Decimal('0.01'))

    @property
    def is_up(self) -> bool:
        return self.change_24h_pct >= 0


class PriceQuote(models.Model):
    """A point-in-time price snapshot, kept for charts and history."""

    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name='quotes')
    price = models.DecimalField(max_digits=18, decimal_places=6)
    source = models.CharField(max_length=16, default='sim')  # 'live' or 'sim'
    fetched_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-fetched_at']
        indexes = [models.Index(fields=['instrument', '-fetched_at'])]

    def __str__(self):
        return f'{self.instrument.symbol} @ {self.price} ({self.fetched_at:%Y-%m-%d %H:%M})'
