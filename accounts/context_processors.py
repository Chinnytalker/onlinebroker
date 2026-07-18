"""Expose language, currency and translations to every template."""

from .reference import (
    COUNTRIES,
    CURRENCIES,
    CURRENCY_SYMBOLS,
    DEFAULT_LANGUAGE,
    LANGUAGES,
    translations_for,
)


def _current_language(request) -> str:
    if request.user.is_authenticated:
        return request.user.preferred_language or DEFAULT_LANGUAGE
    return request.session.get('lang', DEFAULT_LANGUAGE)


def _current_currency(request) -> str:
    if request.user.is_authenticated:
        return request.user.preferred_currency or 'USD'
    return request.session.get('currency', 'USD')


def i18n(request):
    lang = _current_language(request)
    currency = _current_currency(request)
    return {
        't': translations_for(lang),
        'CURRENT_LANG': lang,
        'CURRENT_CURRENCY': currency,
        'CURRENT_CURRENCY_SYMBOL': CURRENCY_SYMBOLS.get(currency, currency),
        'LANGUAGES': LANGUAGES,
        'CURRENCIES': CURRENCIES,
        'COUNTRY_NAMES': [name for name, _, _ in COUNTRIES],
    }
