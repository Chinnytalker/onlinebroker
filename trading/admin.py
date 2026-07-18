"""Admin for orders and positions (read-only history)."""

from django.contrib import admin

from .models import Order, Position


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'created_at', 'user', 'side', 'instrument', 'quantity',
        'fill_price', 'notional', 'commission', 'realized_pnl', 'status',
    )
    list_filter = ('side', 'status', 'instrument__asset_class', 'created_at')
    search_fields = ('user__username', 'user__email', 'instrument__symbol')
    date_hierarchy = 'created_at'
    readonly_fields = [f.name for f in Order._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = (
        'user', 'instrument', 'quantity', 'avg_price',
        'market_value', 'unrealized_pnl', 'realized_pnl',
    )
    list_filter = ('instrument__asset_class',)
    search_fields = ('user__username', 'user__email', 'instrument__symbol')
    readonly_fields = ('user', 'instrument', 'quantity', 'avg_price', 'realized_pnl', 'updated_at')

    def has_add_permission(self, request):
        return False
