"""Admin for instruments and price history."""

from django.contrib import admin

from .models import Instrument, PriceQuote
from .services import refresh_prices


@admin.register(Instrument)
class InstrumentAdmin(admin.ModelAdmin):
    list_display = (
        'symbol', 'name', 'asset_class', 'current_price',
        'change_24h_pct', 'is_active', 'sort_order',
    )
    list_filter = ('asset_class', 'is_active')
    search_fields = ('symbol', 'name', 'external_id')
    list_editable = ('is_active', 'sort_order')
    actions = ['refresh_selected_prices']

    @admin.action(description='Refresh prices now')
    def refresh_selected_prices(self, request, queryset):
        count = refresh_prices(queryset)
        self.message_user(request, f'Refreshed {count} instrument price(s).')


@admin.register(PriceQuote)
class PriceQuoteAdmin(admin.ModelAdmin):
    list_display = ('instrument', 'price', 'source', 'fetched_at')
    list_filter = ('source', 'instrument__asset_class')
    search_fields = ('instrument__symbol',)
    date_hierarchy = 'fetched_at'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
