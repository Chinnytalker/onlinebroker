"""Reference data: currencies, countries, languages and UI translations."""

# (code, symbol, name)
CURRENCIES = [
    ('USD', '$', 'US Dollar'),
    ('EUR', '€', 'Euro'),
    ('GBP', '£', 'British Pound'),
    ('NGN', '₦', 'Nigerian Naira'),
    ('GHS', '₵', 'Ghanaian Cedi'),
    ('KES', 'KSh', 'Kenyan Shilling'),
    ('ZAR', 'R', 'South African Rand'),
    ('JPY', '¥', 'Japanese Yen'),
    ('CNY', '¥', 'Chinese Yuan'),
    ('INR', '₹', 'Indian Rupee'),
    ('CAD', 'C$', 'Canadian Dollar'),
    ('AUD', 'A$', 'Australian Dollar'),
    ('CHF', 'Fr', 'Swiss Franc'),
    ('AED', 'د.إ', 'UAE Dirham'),
    ('SAR', '﷼', 'Saudi Riyal'),
    ('SGD', 'S$', 'Singapore Dollar'),
    ('BRL', 'R$', 'Brazilian Real'),
    ('MXN', 'Mex$', 'Mexican Peso'),
    ('EGP', 'E£', 'Egyptian Pound'),
    ('TRY', '₺', 'Turkish Lira'),
]

CURRENCY_SYMBOLS = {code: symbol for code, symbol, _ in CURRENCIES}
CURRENCY_CODES = {code for code, _, _ in CURRENCIES}

# (name, default_currency, default_language)
COUNTRIES = [
    ('United States', 'USD', 'en'),
    ('United Kingdom', 'GBP', 'en'),
    ('Canada', 'CAD', 'en'),
    ('Australia', 'AUD', 'en'),
    ('Nigeria', 'NGN', 'en'),
    ('Ghana', 'GHS', 'en'),
    ('Kenya', 'KES', 'en'),
    ('South Africa', 'ZAR', 'en'),
    ('Germany', 'EUR', 'de'),
    ('France', 'EUR', 'fr'),
    ('Spain', 'EUR', 'es'),
    ('Italy', 'EUR', 'it'),
    ('Portugal', 'EUR', 'pt'),
    ('Netherlands', 'EUR', 'nl'),
    ('Brazil', 'BRL', 'pt'),
    ('Mexico', 'MXN', 'es'),
    ('Argentina', 'USD', 'es'),
    ('India', 'INR', 'en'),
    ('China', 'CNY', 'zh'),
    ('Japan', 'JPY', 'ja'),
    ('Singapore', 'SGD', 'en'),
    ('United Arab Emirates', 'AED', 'ar'),
    ('Saudi Arabia', 'SAR', 'ar'),
    ('Egypt', 'EGP', 'ar'),
    ('Turkey', 'TRY', 'tr'),
    ('Switzerland', 'CHF', 'de'),
]

COUNTRY_DEFAULTS = {name: (cur, lang) for name, cur, lang in COUNTRIES}

# Languages we ship UI translations for. Others fall back to English.
LANGUAGES = [
    ('en', 'English'),
    ('es', 'Español'),
    ('fr', 'Français'),
    ('pt', 'Português'),
    ('de', 'Deutsch'),
]
LANGUAGE_CODES = {code for code, _ in LANGUAGES}
DEFAULT_LANGUAGE = 'en'

# UI string translations. Keys are used across templates via the ``t`` context
# variable; add keys/languages here to extend coverage.
TRANSLATIONS = {
    'en': {
        'portfolio': 'Portfolio', 'markets': 'Markets', 'leaderboard': 'Leaderboard',
        'orders': 'Orders', 'wallet': 'Wallet', 'profile': 'Profile', 'admin': 'Admin',
        'public_site': 'Public site', 'sign_out': 'Sign out', 'sign_in': 'Sign in',
        'language': 'Language', 'currency': 'Currency',
        'total_equity': 'Total Equity', 'available_cash': 'Available Cash',
        'holdings_value': 'Holdings Value', 'unrealized_pnl': 'Unrealized P&L',
        'open_positions': 'Open positions', 'recent_orders': 'Recent orders',
    },
    'es': {
        'portfolio': 'Cartera', 'markets': 'Mercados', 'leaderboard': 'Clasificación',
        'orders': 'Órdenes', 'wallet': 'Cartera', 'profile': 'Perfil', 'admin': 'Admin',
        'public_site': 'Sitio público', 'sign_out': 'Cerrar sesión', 'sign_in': 'Iniciar sesión',
        'language': 'Idioma', 'currency': 'Moneda',
        'total_equity': 'Patrimonio total', 'available_cash': 'Efectivo disponible',
        'holdings_value': 'Valor de activos', 'unrealized_pnl': 'P&G no realizado',
        'open_positions': 'Posiciones abiertas', 'recent_orders': 'Órdenes recientes',
    },
    'fr': {
        'portfolio': 'Portefeuille', 'markets': 'Marchés', 'leaderboard': 'Classement',
        'orders': 'Ordres', 'wallet': 'Portefeuille', 'profile': 'Profil', 'admin': 'Admin',
        'public_site': 'Site public', 'sign_out': 'Se déconnecter', 'sign_in': 'Se connecter',
        'language': 'Langue', 'currency': 'Devise',
        'total_equity': 'Capitaux propres', 'available_cash': 'Liquidités disponibles',
        'holdings_value': 'Valeur des avoirs', 'unrealized_pnl': 'P&L latent',
        'open_positions': 'Positions ouvertes', 'recent_orders': 'Ordres récents',
    },
    'pt': {
        'portfolio': 'Carteira', 'markets': 'Mercados', 'leaderboard': 'Classificação',
        'orders': 'Ordens', 'wallet': 'Carteira', 'profile': 'Perfil', 'admin': 'Admin',
        'public_site': 'Site público', 'sign_out': 'Sair', 'sign_in': 'Entrar',
        'language': 'Idioma', 'currency': 'Moeda',
        'total_equity': 'Patrimônio total', 'available_cash': 'Dinheiro disponível',
        'holdings_value': 'Valor das posições', 'unrealized_pnl': 'L&P não realizado',
        'open_positions': 'Posições abertas', 'recent_orders': 'Ordens recentes',
    },
    'de': {
        'portfolio': 'Portfolio', 'markets': 'Märkte', 'leaderboard': 'Rangliste',
        'orders': 'Aufträge', 'wallet': 'Wallet', 'profile': 'Profil', 'admin': 'Admin',
        'public_site': 'Öffentliche Seite', 'sign_out': 'Abmelden', 'sign_in': 'Anmelden',
        'language': 'Sprache', 'currency': 'Währung',
        'total_equity': 'Gesamtvermögen', 'available_cash': 'Verfügbares Bargeld',
        'holdings_value': 'Bestandswert', 'unrealized_pnl': 'Nicht realisierter G&V',
        'open_positions': 'Offene Positionen', 'recent_orders': 'Letzte Aufträge',
    },
}


def translations_for(lang: str) -> dict:
    """Return the string map for ``lang``, falling back to English."""
    base = dict(TRANSLATIONS[DEFAULT_LANGUAGE])
    base.update(TRANSLATIONS.get(lang, {}))
    return base
