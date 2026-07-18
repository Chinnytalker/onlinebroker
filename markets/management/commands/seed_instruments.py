"""Seed a starter universe of tradable instruments.

Idempotent: run it as often as you like. Crypto rows carry a CoinGecko id so
they can be priced live; other rows are seeded with a realistic reference price
and driven by the simulated feed.
"""

from decimal import Decimal

from django.core.management.base import BaseCommand

from markets.models import AssetClass, Instrument

INSTRUMENTS = [
    # symbol, name, asset_class, external_id, base_price, sort_order
    # external_id = CoinGecko coin id for crypto, Yahoo Finance symbol otherwise.
    ('BTC', 'Bitcoin', AssetClass.CRYPTO, 'bitcoin', '65000', 10),
    ('ETH', 'Ethereum', AssetClass.CRYPTO, 'ethereum', '3400', 11),
    ('SOL', 'Solana', AssetClass.CRYPTO, 'solana', '150', 12),
    ('XRP', 'XRP', AssetClass.CRYPTO, 'ripple', '0.55', 13),
    ('DOGE', 'Dogecoin', AssetClass.CRYPTO, 'dogecoin', '0.13', 14),

    ('AAPL', 'Apple Inc.', AssetClass.STOCK, 'AAPL', '230', 20),
    ('MSFT', 'Microsoft Corp.', AssetClass.STOCK, 'MSFT', '430', 21),
    ('TSLA', 'Tesla Inc.', AssetClass.STOCK, 'TSLA', '250', 22),
    ('AMZN', 'Amazon.com Inc.', AssetClass.STOCK, 'AMZN', '185', 23),
    ('NVDA', 'NVIDIA Corp.', AssetClass.STOCK, 'NVDA', '120', 24),

    ('EUR/USD', 'Euro / US Dollar', AssetClass.FOREX, 'EURUSD=X', '1.10', 30),
    ('GBP/USD', 'British Pound / US Dollar', AssetClass.FOREX, 'GBPUSD=X', '1.27', 31),
    ('USD/JPY', 'US Dollar / Japanese Yen', AssetClass.FOREX, 'USDJPY=X', '160.00', 32),

    ('XAU', 'Gold (spot, oz)', AssetClass.COMMODITY, 'GC=F', '3200', 40),
    ('WTI', 'Crude Oil (WTI)', AssetClass.COMMODITY, 'CL=F', '80', 41),

    ('SPX', 'S&P 500 Index', AssetClass.INDEX, '^GSPC', '6500', 50),
    ('NDX', 'Nasdaq 100 Index', AssetClass.INDEX, '^NDX', '24000', 51),
]


class Command(BaseCommand):
    help = 'Seed the starter instrument universe (idempotent).'

    def handle(self, *args, **options):
        created, updated = 0, 0
        for symbol, name, asset_class, ext_id, base_price, order in INSTRUMENTS:
            base = Decimal(base_price)
            obj, was_created = Instrument.objects.update_or_create(
                symbol=symbol,
                defaults={
                    'name': name,
                    'asset_class': asset_class,
                    'external_id': ext_id,
                    'base_price': base,
                    'sort_order': order,
                    'is_active': True,
                },
            )
            # Give brand-new rows a starting price so pages render immediately.
            if was_created or not obj.current_price:
                obj.current_price = base
                obj.previous_close = base
                obj.save(update_fields=['current_price', 'previous_close'])
            created += was_created
            updated += not was_created

        self.stdout.write(self.style.SUCCESS(
            f'Instruments seeded: {created} created, {updated} updated.'
        ))
