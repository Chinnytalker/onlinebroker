"""Expose a few platform-wide values to every template."""

from django.conf import settings


def platform(request):
    return {
        'PLATFORM_NAME': settings.PLATFORM_NAME,
        'PLATFORM_CURRENCY': settings.PLATFORM_CURRENCY,
    }
