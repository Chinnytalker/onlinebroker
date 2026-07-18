"""Forms for the trader-facing UI."""

from decimal import Decimal

from django import forms

from trading.models import OrderSide


class TradeForm(forms.Form):
    """Place a market buy or sell for a single instrument."""

    side = forms.ChoiceField(choices=OrderSide.choices)
    quantity = forms.DecimalField(
        max_digits=18,
        decimal_places=8,
        min_value=Decimal('0.00000001'),
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': 'any',
            'placeholder': '0.00',
        }),
    )
