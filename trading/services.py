"""Trade execution.

A market order is priced at the current feed price, charged a commission, and
settled against the trader's virtual wallet in a single database transaction so
the wallet, ledger, position and order records can never drift out of sync.
"""

from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Sum

from markets.models import Instrument
from markets.services import get_price
from wallet.models import EntryType
from wallet.services import InsufficientFunds, apply_transaction

from .models import Order, OrderSide, OrderStatus, Position

TWO_PLACES = Decimal('0.01')


class TradeError(Exception):
    """Raised when an order cannot be executed (bad input, funds, holdings)."""


def _money(value) -> Decimal:
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _commission(notional: Decimal) -> Decimal:
    return _money(notional * settings.TRADING_COMMISSION_RATE)


@transaction.atomic
def execute_market_order(user, instrument: Instrument, side: str, quantity: Decimal) -> Order:
    """Execute a market buy or sell for ``user`` and return the filled Order."""
    quantity = Decimal(quantity)
    if quantity <= 0:
        raise TradeError('Quantity must be greater than zero.')
    if not instrument.is_active:
        raise TradeError(f'{instrument.symbol} is not currently tradable.')

    price = get_price(instrument)
    notional = _money(price * quantity)
    commission = _commission(notional)

    wallet = user.wallet
    position, _ = Position.objects.select_for_update().get_or_create(
        user=user, instrument=instrument,
    )

    if side == OrderSide.BUY:
        return _fill_buy(user, wallet, instrument, position, quantity, price, notional, commission)
    elif side == OrderSide.SELL:
        return _fill_sell(user, wallet, instrument, position, quantity, price, notional, commission)
    raise TradeError(f'Unknown order side: {side!r}')


def _fill_buy(user, wallet, instrument, position, quantity, price, notional, commission):
    total_cost = notional + commission
    if wallet.balance < total_cost:
        raise TradeError(
            f'Insufficient funds: need {total_cost:,.2f}, have {wallet.balance:,.2f}.'
        )

    order = Order.objects.create(
        user=user, instrument=instrument, side=OrderSide.BUY,
        quantity=quantity, fill_price=price, notional=notional,
        commission=commission, status=OrderStatus.FILLED,
    )

    # Cash out: notional then commission, each as its own ledger line.
    apply_transaction(
        wallet, amount=-notional, entry_type=EntryType.TRADE_BUY,
        description=f'Buy {quantity} {instrument.symbol} @ {price}',
        reference=f'order:{order.id}',
    )
    if commission:
        apply_transaction(
            wallet, amount=-commission, entry_type=EntryType.COMMISSION,
            description=f'Commission on order {order.id}', reference=f'order:{order.id}',
        )

    # Weighted-average cost update.
    new_qty = position.quantity + quantity
    position.avg_price = ((position.cost_basis + notional) / new_qty).quantize(Decimal('0.000001'))
    position.quantity = new_qty
    position.save(update_fields=['quantity', 'avg_price', 'updated_at'])
    return order


def _fill_sell(user, wallet, instrument, position, quantity, price, notional, commission):
    if position.quantity < quantity:
        raise TradeError(
            f'Not enough to sell: holding {position.quantity} {instrument.symbol}, '
            f'tried to sell {quantity}.'
        )

    realized = _money((price - position.avg_price) * quantity - commission)
    proceeds = notional - commission

    order = Order.objects.create(
        user=user, instrument=instrument, side=OrderSide.SELL,
        quantity=quantity, fill_price=price, notional=notional,
        commission=commission, realized_pnl=realized, status=OrderStatus.FILLED,
    )

    apply_transaction(
        wallet, amount=notional, entry_type=EntryType.TRADE_SELL,
        description=f'Sell {quantity} {instrument.symbol} @ {price}',
        reference=f'order:{order.id}',
    )
    if commission:
        apply_transaction(
            wallet, amount=-commission, entry_type=EntryType.COMMISSION,
            description=f'Commission on order {order.id}', reference=f'order:{order.id}',
        )

    # Reduce the holding; avg_price is unchanged on a partial sell.
    position.quantity -= quantity
    position.realized_pnl += realized
    if position.quantity == 0:
        position.avg_price = Decimal('0')
    position.save(update_fields=['quantity', 'avg_price', 'realized_pnl', 'updated_at'])
    return order


def portfolio_summary(user) -> dict:
    """Aggregate cash, holdings value and P&L for a trader's dashboard."""
    wallet = user.wallet
    positions = list(
        Position.objects.filter(user=user, quantity__gt=0).select_related('instrument')
    )

    holdings_value = sum((p.market_value for p in positions), Decimal('0.00'))
    unrealized = sum((p.unrealized_pnl for p in positions), Decimal('0.00'))
    realized_total = Position.objects.filter(user=user).aggregate(
        total=Sum('realized_pnl')
    )['total'] or Decimal('0.00')

    equity = _money(wallet.balance + holdings_value)
    return {
        'cash': wallet.balance,
        'holdings_value': _money(holdings_value),
        'equity': equity,
        'unrealized_pnl': _money(unrealized),
        'realized_pnl': _money(realized_total),
        'positions': positions,
        'currency': wallet.currency,
    }
