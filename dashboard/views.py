"""Trader-facing views: dashboard, markets, trade ticket, history."""

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from accounts.reference import CURRENCY_SYMBOLS
from markets.models import Instrument
from markets.services import get_fx_rate, get_price_series, refresh_prices

from decimal import Decimal as _D
from trading.models import Order, Position
from trading.services import TradeError, execute_market_order, portfolio_summary
from wallet.models import LedgerEntry

from .forms import TradeForm

User = get_user_model()


def _sparkline_points(series, width=560, height=150, pad=6):
    """Turn a price series into an SVG polyline 'points' string."""
    if not series or len(series) < 2:
        return '', True
    lo, hi = min(series), max(series)
    span = (hi - lo) or 1
    n = len(series)
    pts = []
    for i, v in enumerate(series):
        x = pad + (i / (n - 1)) * (width - 2 * pad)
        y = pad + (1 - (v - lo) / span) * (height - 2 * pad)
        pts.append(f'{x:.1f},{y:.1f}')
    return ' '.join(pts), series[-1] >= series[0]


def landing(request):
    """Public marketing home page with a live market snapshot."""
    instruments = list(Instrument.objects.filter(is_active=True))
    refresh_prices(instruments)

    by_symbol = {i.symbol: i for i in instruments}
    hero = by_symbol.get('BTC') or (instruments[0] if instruments else None)
    hero_series, hero_up = [], True
    if hero:
        hero_series = get_price_series(hero, points=48)
        _, hero_up = _sparkline_points(hero_series)

    # A few instruments to populate the mock "portfolio preview" panel.
    preview = [by_symbol[s] for s in ('BTC', 'ETH', 'AAPL', 'XAU') if s in by_symbol]

    context = {
        'instruments': instruments,
        'hero': hero,
        'hero_series': hero_series,
        'hero_up': hero_up,
        'preview': preview,
    }
    return render(request, 'dashboard/landing.html', context)


def market_snapshot(request):
    """Public JSON feed powering the live landing-page ticker.

    Refreshes are throttled so frequent polling can't hammer the live API.
    """
    if not cache.get('landing_snapshot_fresh'):
        refresh_prices()
        cache.set('landing_snapshot_fresh', True, 10)

    instruments = Instrument.objects.filter(is_active=True)
    data = [{
        'symbol': i.symbol,
        'name': i.name,
        'price': float(i.price),
        'change_pct': float(i.change_24h_pct),
        'is_up': i.is_up,
    } for i in instruments]
    return JsonResponse({'instruments': data})


@login_required
def portfolio_data(request):
    """JSON feed for the live-updating equity figure on the portfolio page."""
    held = Instrument.objects.filter(
        positions__user=request.user, positions__quantity__gt=0
    ).distinct()
    refresh_prices(list(held))

    s = portfolio_summary(request.user)
    _, symbol, rate = _fx(request.user)
    r = float(rate)
    return JsonResponse({
        'currency': symbol,  # display symbol used as the value prefix
        'equity': float(s['equity']) * r,
        'cash': float(s['cash']) * r,
        'holdings_value': float(s['holdings_value']) * r,
        'unrealized_pnl': float(s['unrealized_pnl']) * r,
        'realized_pnl': float(s['realized_pnl']) * r,
        'positions_count': len(s['positions']),
    })


def _fx(user):
    """Return (currency_code, symbol, USD->currency rate) for a user."""
    currency = (user.preferred_currency or 'USD').upper()
    return currency, CURRENCY_SYMBOLS.get(currency, currency), get_fx_rate(currency)


@login_required
def home(request):
    """Portfolio overview: equity, cash, holdings and P&L (in the user's currency)."""
    summary = portfolio_summary(request.user)
    currency, symbol, rate = _fx(request.user)

    def conv(v):
        return (_D(v) * rate).quantize(_D('0.01'))

    disp = {
        'symbol': symbol, 'code': currency,
        'equity': conv(summary['equity']), 'cash': conv(summary['cash']),
        'holdings_value': conv(summary['holdings_value']),
        'unrealized_pnl': conv(summary['unrealized_pnl']),
        'realized_pnl': conv(summary['realized_pnl']),
    }
    positions = [{
        'symbol': p.instrument.symbol, 'name': p.instrument.name, 'qty': p.quantity,
        'avg': conv(p.avg_price), 'last': conv(p.instrument.price),
        'mv': conv(p.market_value), 'upnl': conv(p.unrealized_pnl), 'upnl_pct': p.unrealized_pnl_pct,
    } for p in summary['positions']]
    orders = [{
        'created_at': o.created_at, 'side': o.side, 'side_label': o.get_side_display(),
        'symbol': o.instrument.symbol, 'qty': o.quantity,
        'price': conv(o.fill_price or 0), 'value': conv(o.notional),
    } for o in Order.objects.filter(user=request.user).select_related('instrument')[:8]]

    context = {
        'summary': summary,
        'disp': disp,
        'positions': positions,
        'recent_orders': orders,
        'active_nav': 'home',
    }
    return render(request, 'dashboard/home.html', context)


@login_required
def markets(request):
    """Browse the tradable universe with live-ish prices.

    Search and asset-class filtering happen client-side, so the full active
    universe is rendered and filtered instantly in the browser.
    """
    instruments = list(Instrument.objects.filter(is_active=True))
    # Nudge the feed forward so the board feels alive on each visit.
    refresh_prices(instruments)

    return render(request, 'dashboard/markets.html', {
        'instruments': instruments,
        'active_nav': 'markets',
    })


@login_required
def trade(request, symbol):
    """Trade ticket for one instrument."""
    instrument = get_object_or_404(Instrument, symbol=symbol, is_active=True)
    refresh_prices([instrument])

    position = request.user.positions.filter(instrument=instrument, quantity__gt=0).first()

    if request.method == 'POST':
        form = TradeForm(request.POST)
        if form.is_valid():
            try:
                order = execute_market_order(
                    request.user,
                    instrument,
                    form.cleaned_data['side'],
                    form.cleaned_data['quantity'],
                )
            except TradeError as exc:
                messages.error(request, str(exc))
            else:
                messages.success(
                    request,
                    f'{order.get_side_display()} filled: {order.quantity} '
                    f'{instrument.symbol} @ {order.fill_price}.',
                )
                return redirect('dashboard:trade', symbol=instrument.symbol)
    else:
        form = TradeForm()

    context = {
        'instrument': instrument,
        'position': position,
        'form': form,
        'wallet': request.user.wallet,
        'active_nav': 'markets',
    }
    return render(request, 'dashboard/trade.html', context)


@login_required
def price_data(request, symbol):
    """JSON feed powering the live trade-page chart."""
    instrument = get_object_or_404(Instrument, symbol=symbol, is_active=True)
    refresh_prices([instrument])
    return JsonResponse({
        'symbol': instrument.symbol,
        'name': instrument.name,
        'price': float(instrument.price),
        'change_pct': float(instrument.change_24h_pct),
        'is_up': instrument.is_up,
        'series': get_price_series(instrument, points=60),
    })


@login_required
def leaderboard(request):
    """Rank all active traders by total profit (realized + unrealized)."""
    # Freshen prices once so everyone is marked to the same market.
    refresh_prices()

    positions = (
        Position.objects.select_related('instrument', 'user')
        .filter(user__is_active=True)
    )
    by_user = {}
    for pos in positions:
        row = by_user.setdefault(pos.user_id, {
            'user': pos.user, 'holdings': Decimal('0.00'),
            'unrealized': Decimal('0.00'), 'realized': Decimal('0.00'),
        })
        if pos.quantity > 0:
            row['holdings'] += pos.market_value
            row['unrealized'] += pos.unrealized_pnl
        row['realized'] += pos.realized_pnl

    rows = []
    traders = (
        User.objects.filter(is_active=True, is_superuser=False)
        .select_related('wallet')
    )
    for user in traders:
        if not hasattr(user, 'wallet'):
            continue
        agg = by_user.get(user.id, {})
        holdings = agg.get('holdings', Decimal('0.00'))
        unrealized = agg.get('unrealized', Decimal('0.00'))
        realized = agg.get('realized', Decimal('0.00'))
        equity = user.wallet.balance + holdings
        rows.append({
            'user': user,
            'equity': equity,
            'total_pnl': realized + unrealized,
            'realized': realized,
            'unrealized': unrealized,
            'is_me': user.id == request.user.id,
        })

    rows.sort(key=lambda r: r['total_pnl'], reverse=True)
    for i, row in enumerate(rows, start=1):
        row['rank'] = i

    return render(request, 'dashboard/leaderboard.html', {
        'rows': rows,
        'currency': request.user.wallet.currency,
        'active_nav': 'leaderboard',
    })


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).select_related('instrument')
    page = Paginator(orders, 25).get_page(request.GET.get('page'))
    return render(request, 'dashboard/orders.html', {'orders': page, 'active_nav': 'orders'})


@login_required
def wallet_history(request):
    """Cash ledger for the signed-in trader."""
    entries = LedgerEntry.objects.filter(wallet=request.user.wallet).select_related('created_by')
    page = Paginator(entries, 30).get_page(request.GET.get('page'))
    return render(
        request,
        'dashboard/wallet.html',
        {'entries': page, 'wallet': request.user.wallet, 'active_nav': 'wallet'},
    )
