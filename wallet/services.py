"""Wallet operations.

All balance mutations go through :func:`apply_transaction`, which runs inside a
database transaction and row-locks the wallet so concurrent trades or admin
adjustments cannot corrupt the balance. Callers never write ``wallet.balance``
directly.
"""

from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction

from .models import EntryType, LedgerEntry, Wallet

TWO_PLACES = Decimal('0.01')


class InsufficientFunds(Exception):
    """Raised when a debit would push the balance below zero."""


def _quantize(value: Decimal) -> Decimal:
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


@transaction.atomic
def apply_transaction(
    wallet: Wallet,
    *,
    amount: Decimal,
    entry_type: str,
    description: str = '',
    reference: str = '',
    created_by=None,
    allow_negative: bool = False,
) -> LedgerEntry:
    """Apply a signed ``amount`` to ``wallet`` and record a ledger entry.

    Positive amounts credit the wallet, negative amounts debit it. Returns the
    created :class:`LedgerEntry`. Raises :class:`InsufficientFunds` if a debit
    would overdraw the wallet (unless ``allow_negative`` is set).
    """
    amount = _quantize(amount)

    # Lock this wallet row for the duration of the transaction.
    locked = Wallet.objects.select_for_update().get(pk=wallet.pk)

    new_balance = _quantize(locked.balance + amount)
    if new_balance < 0 and not allow_negative:
        raise InsufficientFunds(
            f'Balance {locked.balance:,.2f} cannot absorb {amount:,.2f}.'
        )

    locked.balance = new_balance
    locked.save(update_fields=['balance', 'updated_at'])

    entry = LedgerEntry.objects.create(
        wallet=locked,
        entry_type=entry_type,
        amount=amount,
        balance_after=new_balance,
        description=description,
        reference=reference,
        created_by=created_by,
    )

    # Keep the caller's in-memory instance consistent.
    wallet.balance = new_balance
    return entry


def admin_adjust_balance(wallet: Wallet, *, amount: Decimal, reason: str, staff_user) -> LedgerEntry:
    """Staff-facing helper to credit or debit a trader's balance.

    ``amount`` may be positive (credit) or negative (debit). The adjustment is
    recorded in the ledger with the acting staff member attached, so every
    manual change is auditable.
    """
    amount = _quantize(amount)
    if amount == 0:
        raise ValueError('Adjustment amount must be non-zero.')

    entry_type = EntryType.ADMIN_CREDIT if amount > 0 else EntryType.ADMIN_DEBIT
    description = reason.strip() or (
        'Manual credit' if amount > 0 else 'Manual debit'
    )
    # Admin debits are allowed to overdraw so staff can correct any balance.
    return apply_transaction(
        wallet,
        amount=amount,
        entry_type=entry_type,
        description=description,
        created_by=staff_user,
        allow_negative=True,
    )
