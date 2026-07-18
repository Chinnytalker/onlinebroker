"""Admin interface for wallets and the ledger.

The headline feature here is staff balance control: from a wallet's change page
(or by selecting wallets in the list), an admin can credit or debit a trader's
virtual balance. Every adjustment is written to the append-only ledger with the
acting staff member recorded, so the action is always auditable.
"""

from django.contrib import admin, messages
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.html import format_html

from .forms import BalanceAdjustmentForm
from .models import LedgerEntry, Wallet
from .services import InsufficientFunds, admin_adjust_balance


class LedgerEntryInline(admin.TabularInline):
    model = LedgerEntry
    extra = 0
    can_delete = False
    fields = ('created_at', 'entry_type', 'amount', 'balance_after', 'description', 'created_by')
    readonly_fields = fields
    ordering = ('-created_at', '-id')

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('user', 'balance_display', 'currency', 'updated_at', 'adjust_link')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('user', 'balance', 'currency', 'created_at', 'updated_at')
    inlines = [LedgerEntryInline]
    actions = ['bulk_adjust_action']

    @admin.display(description='Balance', ordering='balance')
    def balance_display(self, obj):
        return f'{obj.currency} {obj.balance:,.2f}'

    @admin.display(description='Actions')
    def adjust_link(self, obj):
        url = reverse('admin:wallet_wallet_adjust', args=[obj.pk])
        return format_html('<a class="button" href="{}">Adjust balance</a>', url)

    # -- custom URL for the single-wallet adjustment form --------------------

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                '<int:wallet_id>/adjust/',
                self.admin_site.admin_view(self.adjust_balance_view),
                name='wallet_wallet_adjust',
            ),
        ]
        return custom + urls

    def adjust_balance_view(self, request, wallet_id):
        wallet = self.get_object(request, wallet_id)
        if wallet is None:
            self.message_user(request, 'Wallet not found.', level=messages.ERROR)
            return redirect('admin:wallet_wallet_changelist')

        if request.method == 'POST':
            form = BalanceAdjustmentForm(request.POST)
            if form.is_valid():
                try:
                    entry = admin_adjust_balance(
                        wallet,
                        amount=form.signed_amount(),
                        reason=form.cleaned_data['reason'],
                        staff_user=request.user,
                    )
                except (InsufficientFunds, ValueError) as exc:
                    self.message_user(request, str(exc), level=messages.ERROR)
                else:
                    self.message_user(
                        request,
                        f'Applied {entry.amount:,.2f}. New balance: '
                        f'{wallet.currency} {entry.balance_after:,.2f}.',
                        level=messages.SUCCESS,
                    )
                    return redirect('admin:wallet_wallet_change', wallet.pk)
        else:
            form = BalanceAdjustmentForm()

        context = {
            **self.admin_site.each_context(request),
            'title': f'Adjust balance for {wallet.user.display_name}',
            'wallet': wallet,
            'form': form,
            'opts': self.model._meta,
        }
        return render(request, 'admin/wallet/adjust_balance.html', context)

    @admin.action(description='Adjust balance (credit/debit)')
    def bulk_adjust_action(self, request, queryset):
        # For a single selection, jump straight to the dedicated form.
        if queryset.count() == 1:
            return redirect('admin:wallet_wallet_adjust', queryset.first().pk)
        self.message_user(
            request,
            'Please select exactly one wallet, then use the "Adjust balance" button.',
            level=messages.WARNING,
        )


@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'wallet', 'entry_type', 'amount', 'balance_after', 'created_by')
    list_filter = ('entry_type', 'created_at')
    search_fields = ('wallet__user__username', 'wallet__user__email', 'description', 'reference')
    readonly_fields = (
        'wallet', 'entry_type', 'amount', 'balance_after',
        'description', 'reference', 'created_by', 'created_at',
    )
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        # The ledger is append-only.
        return False
