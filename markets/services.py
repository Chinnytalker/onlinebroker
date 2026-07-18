"""Price feed.

Crypto instruments with a CoinGecko ``external_id`` are priced from the free
CoinGecko API when ``ENABLE_LIVE_PRICES`` is on. Everything else -- and any
instrument the API can't reach -- is priced by a lightweight simulated random
walk anchored to the instrument's seed price. This keeps the platform fully
functional offline, which matters in a classroom.
"""

import logging
import random
from concurrent.futures import ThreadPoolExecutor
from decimal import ROUND_HALF_UP, Decimal

import requests
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from .models import AssetClass, Instrument, PriceQuote

logger = logging.getLogger(__name__)

SIX_PLACES = Decimal('0.000001')

# Yahoo Finance chart endpoint: keyless, covers stocks, forex, commodities and
# indices. One request per symbol, so we fan them out across a small thread pool.
YAHOO_CHART = 'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}'
_YAHOO_HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; MeridianPaperTrading/1.0)'}

# Per-asset-class step volatility for the simulated feed (fraction of price).
_SIM_VOLATILITY = {
    AssetClass.CRYPTO: Decimal('0.010'),
    AssetClass.STOCK: Decimal('0.004'),
    AssetClass.FOREX: Decimal('0.0015'),
    AssetClass.COMMODITY: Decimal('0.005'),
    AssetClass.INDEX: Decimal('0.003'),
}


def _q(value) -> Decimal:
    return Decimal(value).quantize(SIX_PLACES, rounding=ROUND_HALF_UP)


def _fetch_live_crypto(instruments):
    """Return {instrument_id: Decimal price} for crypto via CoinGecko."""
    ids = {inst.external_id: inst for inst in instruments if inst.external_id}
    if not ids:
        return {}

    try:
        resp = requests.get(
            f'{settings.COINGECKO_API_BASE}/simple/price',
            params={'ids': ','.join(ids), 'vs_currencies': 'usd'},
            timeout=6,
        )
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning('Live crypto price fetch failed, using simulation: %s', exc)
        return {}

    prices = {}
    for coin_id, inst in ids.items():
        usd = data.get(coin_id, {}).get('usd')
        if usd is not None:
            prices[inst.id] = _q(usd)
    return prices


# Approximate USD -> currency rates, used offline or when a live rate fails.
_FX_FALLBACK = {
    'USD': 1, 'EUR': 0.92, 'GBP': 0.79, 'NGN': 1550, 'GHS': 15.5, 'KES': 129,
    'ZAR': 18.3, 'JPY': 158, 'CNY': 7.2, 'INR': 83.5, 'CAD': 1.37, 'AUD': 1.52,
    'CHF': 0.88, 'AED': 3.67, 'SAR': 3.75, 'SGD': 1.35, 'BRL': 5.4, 'MXN': 18.5,
    'EGP': 48, 'TRY': 33,
}


def get_fx_rate(currency: str) -> Decimal:
    """Return the USD -> ``currency`` exchange rate (live where possible)."""
    currency = (currency or 'USD').upper()
    if currency == 'USD':
        return Decimal('1')

    key = f'fx:{currency}'
    cached = cache.get(key)
    if cached is not None:
        return Decimal(cached)

    rate = None
    if settings.ENABLE_LIVE_PRICES:
        _, price = _fetch_one_yahoo(f'USD{currency}=X')
        if price and price > 0:
            rate = price
    if rate is None:
        rate = Decimal(str(_FX_FALLBACK.get(currency, 1)))

    cache.set(key, str(rate), 3600)  # rates change slowly; cache an hour
    return rate


def _fetch_one_yahoo(symbol: str):
    """Fetch a single live price from Yahoo. Returns (symbol, Decimal|None)."""
    try:
        resp = requests.get(
            YAHOO_CHART.format(symbol=symbol),
            params={'interval': '1d', 'range': '1d'},
            headers=_YAHOO_HEADERS,
            timeout=5,
        )
        resp.raise_for_status()
        meta = resp.json()['chart']['result'][0]['meta']
        price = meta.get('regularMarketPrice')
        return symbol, (_q(price) if price is not None else None)
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as exc:
        logger.debug('Yahoo fetch failed for %s: %s', symbol, exc)
        return symbol, None


def _fetch_live_yahoo(instruments):
    """Return {instrument_id: Decimal price} for non-crypto instruments.

    Each instrument's ``external_id`` holds its Yahoo symbol (e.g. AAPL,
    EURUSD=X, GC=F, ^GSPC). Requests run concurrently so a dozen symbols refresh
    in well under a second; any symbol that fails simply falls back to the
    simulated feed.
    """
    by_symbol = {inst.external_id: inst for inst in instruments if inst.external_id}
    if not by_symbol:
        return {}

    prices = {}
    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for symbol, price in pool.map(_fetch_one_yahoo, list(by_symbol)):
                if price is not None:
                    prices[by_symbol[symbol].id] = price
    except Exception as exc:  # never let the feed take down a page render
        logger.warning('Yahoo batch fetch failed, using simulation: %s', exc)
    return prices


def _simulate_price(instrument: Instrument) -> Decimal:
    """One random-walk step from the instrument's last known price."""
    last = instrument.price
    vol = _SIM_VOLATILITY.get(instrument.asset_class, Decimal('0.004'))
    # Gaussian step, clamped so a single tick can't move wildly.
    step = Decimal(str(random.gauss(0, float(vol))))
    step = max(min(step, vol * 3), -vol * 3)
    new_price = last * (Decimal('1') + step)
    # Keep prices from drifting to nonsense; tether loosely to the seed.
    floor = instrument.base_price * Decimal('0.5')
    ceil = instrument.base_price * Decimal('2.0')
    new_price = max(min(new_price, ceil), floor)
    return _q(new_price)


def refresh_prices(instruments=None) -> int:
    """Refresh prices for the given instruments (default: all active ones).

    Returns the number of instruments updated.
    """
    if instruments is None:
        instruments = list(Instrument.objects.filter(is_active=True))
    else:
        instruments = list(instruments)
    if not instruments:
        return 0

    live = {}
    # Only hit the external APIs periodically (shared cooldown); between live
    # pulls the simulated walk keeps every instrument moving. This protects the
    # providers from rapid page/poll traffic while keeping prices real.
    if settings.ENABLE_LIVE_PRICES and not cache.get('live_fetch_cooldown'):
        cache.set('live_fetch_cooldown', True, settings.LIVE_FETCH_COOLDOWN)
        crypto = [i for i in instruments if i.asset_class == AssetClass.CRYPTO]
        others = [i for i in instruments if i.asset_class != AssetClass.CRYPTO]
        live.update(_fetch_live_crypto(crypto))
        live.update(_fetch_live_yahoo(others))

    now = timezone.now()
    quotes = []
    for inst in instruments:
        if inst.id in live:
            new_price, source = live[inst.id], 'live'
        else:
            new_price, source = _simulate_price(inst), 'sim'

        # Roll the previous close forward the first time we ever price it.
        if not inst.previous_close:
            inst.previous_close = inst.price or new_price

        inst.current_price = new_price
        inst.price_updated_at = now
        inst.save(update_fields=['current_price', 'previous_close', 'price_updated_at'])
        quotes.append(PriceQuote(instrument=inst, price=new_price, source=source, fetched_at=now))

    PriceQuote.objects.bulk_create(quotes)
    return len(instruments)


def get_price_series(instrument: Instrument, points: int = 60) -> list[float]:
    """Return up to ``points`` recent prices (oldest first) for charting.

    Real recorded quotes are used when we have them. Early on there is little
    history, so we backfill older points with a deterministic random walk
    (seeded by the instrument id) that lands on the earliest real price -- this
    gives a believable chart from the first page load and seamlessly gives way
    to genuine data as quotes accumulate.
    """
    real = list(
        instrument.quotes.order_by('-fetched_at')[:points].values_list('price', flat=True)
    )
    real = [float(p) for p in reversed(real)]  # oldest -> newest
    if not real:
        real = [float(instrument.price)]

    missing = points - len(real)
    if missing <= 0:
        return real[-points:]

    # Walk backwards from the earliest real point to fabricate history.
    rng = random.Random(instrument.id)
    vol = float(_SIM_VOLATILITY.get(instrument.asset_class, Decimal('0.004')))
    anchor = real[0]
    backfill = []
    price = anchor
    for _ in range(missing):
        price = price / (1 + rng.gauss(0, vol))
        backfill.append(round(price, 6))
    backfill.reverse()  # oldest -> newest, ending just before the anchor
    return backfill + real


def get_price(instrument: Instrument) -> Decimal:
    """Return a fresh price for one instrument, refreshing if stale.

    Freshness is gated by ``PRICE_CACHE_SECONDS`` so rapid page loads don't
    hammer the live API.
    """
    cache_key = f'price_fresh:{instrument.id}'
    if not cache.get(cache_key):
        refresh_prices([instrument])
        cache.set(cache_key, True, settings.PRICE_CACHE_SECONDS)
        instrument.refresh_from_db(fields=['current_price', 'previous_close', 'price_updated_at'])
    return instrument.price
