"""Continuously refresh instrument prices on a fixed interval.

A dependency-free background worker: run it in its own terminal and it keeps the
whole market moving (prices, charts, portfolio equity) even when nobody is
clicking around.

    python manage.py run_price_ticker            # every 15s (default)
    python manage.py run_price_ticker --interval 5
    python manage.py run_price_ticker --once     # single refresh, then exit

For a "set it and forget it" setup, point Windows Task Scheduler (or cron) at
``manage.py refresh_prices`` on a schedule instead; this command is the simplest
option for local/classroom use.
"""

import signal
import time

from django.core.management.base import BaseCommand
from django.utils import timezone

from markets.services import refresh_prices


class Command(BaseCommand):
    help = 'Continuously refresh instrument prices until interrupted (Ctrl-C).'

    def add_arguments(self, parser):
        parser.add_argument('--interval', type=int, default=15,
                            help='Seconds between refreshes (default: 15).')
        parser.add_argument('--once', action='store_true',
                            help='Refresh a single time and exit.')

    def handle(self, *args, **options):
        if options['once']:
            count = refresh_prices()
            self.stdout.write(self.style.SUCCESS(f'Refreshed {count} instrument price(s).'))
            return

        interval = max(1, options['interval'])
        self._running = True

        def _stop(signum, frame):
            self._running = False

        # Ctrl-C / termination -> clean shutdown. Guard for platforms that
        # don't support a given signal.
        for sig in (signal.SIGINT, getattr(signal, 'SIGTERM', None)):
            if sig is not None:
                try:
                    signal.signal(sig, _stop)
                except (ValueError, OSError):
                    pass

        self.stdout.write(self.style.SUCCESS(
            f'Price ticker started. Refreshing every {interval}s. Press Ctrl-C to stop.'
        ))

        while self._running:
            try:
                count = refresh_prices()
                self.stdout.write(f'{timezone.now():%H:%M:%S}  refreshed {count} price(s)')
            except Exception as exc:  # keep the ticker alive through transient errors
                self.stderr.write(f'{timezone.now():%H:%M:%S}  refresh failed: {exc}')

            # Sleep in 1s slices so shutdown is responsive.
            for _ in range(interval):
                if not self._running:
                    break
                time.sleep(1)

        self.stdout.write(self.style.WARNING('Price ticker stopped.'))
