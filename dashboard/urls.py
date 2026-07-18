"""Trader-facing routes."""

from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.landing, name='landing'),
    path('dashboard/', views.home, name='home'),
    path('markets/', views.markets, name='markets'),
    path('leaderboard/', views.leaderboard, name='leaderboard'),
    # ``path`` converter so instruments with a slash (e.g. EUR/USD) route cleanly.
    path('trade/<path:symbol>/', views.trade, name='trade'),
    path('api/price/<path:symbol>/', views.price_data, name='price_data'),
    path('api/markets/', views.market_snapshot, name='market_snapshot'),
    path('api/portfolio/', views.portfolio_data, name='portfolio_data'),
    path('orders/', views.order_history, name='orders'),
    path('wallet/', views.wallet_history, name='wallet'),
]
