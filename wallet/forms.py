"""Forms used by the admin balance-control workflow."""

from decimal import Decimal

from django import forms


class BalanceAdjustmentForm(forms.Form):
    """Collects a signed amount and a reason for a manual balance change."""

    ACTION_CHOICES = (
        ('credit', 'Credit (increase balance)'),
        ('debit', 'Debit (decrease balance)'),
    )

    action = forms.ChoiceField(choices=ACTION_CHOICES, widget=forms.RadioSelect)
    amount = forms.DecimalField(
        max_digits=18,
        decimal_places=2,
        min_value=Decimal('0.01'),
        help_text='Absolute amount to apply (always positive).',
    )
    reason = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'size': 60}),
        help_text='Recorded in the audit trail.',
    )

    def signed_amount(self) -> Decimal:
        amount = self.cleaned_data['amount']
        return amount if self.cleaned_data['action'] == 'credit' else -amount
