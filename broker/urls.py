"""URL configuration for the paper-trading platform."""

from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'Meridian Capital Markets Administration'
admin.site.site_title = 'Meridian Admin'
admin.site.index_title = 'Platform administration'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('support/', include('support.urls')),
    path('', include('dashboard.urls')),
]
