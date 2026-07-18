"""Refresh all instrument prices once.

Run on a schedule (cron / Task Scheduler) to keep the feed moving, e.g. every
minute:  ``python manage.py refresh_prices``
"""

from django.core.management.base import BaseCommand

from markets.services import refresh_prices


class Command(BaseCommand):
    help = 'Refresh prices for all active instruments (live where available).'

    def handle(self, *args, **options):
        count = refresh_prices()
        self.stdout.write(self.style.SUCCESS(f'Refreshed {count} instrument price(s).'))
