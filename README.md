# Meridian Paper Trading

A professional **paper-trading (simulated) platform** for teaching people how to
trade. Users get a virtual cash balance and buy/sell real-world instruments
(crypto, stocks, forex, commodities, indices) at live-or-simulated prices.
**No real money is ever involved** — every balance and trade is virtual, and a
banner across the app makes that clear.

## Features

- **Accounts** — email/username registration, login, profile. New accounts open
  with a **zero** balance; staff fund each trader manually from the admin.
- **Leaderboard** — all traders ranked by total profit & loss (realized +
  unrealized), so users can compete.
- **Wallet + ledger** — every balance change is written to an append-only ledger
  (audit trail). Balances are `Decimal` and mutated only inside row-locked
  transactions, so trades and admin edits can't corrupt them.
- **Markets** — seeded universe of instruments, all priced live: crypto via the
  free CoinGecko API, and stocks, forex, commodities and indices via Yahoo
  Finance (both keyless). Charts stream every second between live pulls, and any
  failed fetch falls back to a simulated random-walk feed so the platform still
  works fully offline.
- **Trading** — market buy/sell with commission, weighted-average cost basis,
  realized & unrealized P&L, positions and full order history.
- **Admin control** — from the Django admin, staff can **credit or debit any
  trader's balance** (with a reason, recorded against the acting staff member),
  view the ledger, refresh prices, and inspect all orders and positions.

## Tech

Django 6, SQLite (default), `requests` for market data, `python-dotenv` for
config. No front-end build step — server-rendered templates with a custom theme.

## Quick start

```bash
# 1. Install dependencies (inside your virtualenv)
pip install -r requirements.txt

# 2. (optional) configure — copy and edit environment defaults
cp .env.example .env

# 3. Set up the database
python manage.py migrate

# 4. Load the starter instrument universe
python manage.py seed_instruments

# 5. Create an admin/instructor account
python manage.py createsuperuser

# 6. Run
python manage.py runserver
```

Then:
- Trader app: http://127.0.0.1:8000/
- Admin (balance control): http://127.0.0.1:8000/admin/

## Keeping prices moving

Prices refresh on page load (throttled by `PRICE_CACHE_SECONDS`). To keep the
whole market ticking even when nobody is browsing, run the background ticker in
its own terminal:

```bash
python manage.py run_price_ticker            # refresh every 15s
python manage.py run_price_ticker --interval 5
```

Prefer a system scheduler? Point **Windows Task Scheduler** (or cron) at a
single-shot refresh on whatever cadence you like:

```bash
python manage.py refresh_prices
```

The public landing page lives at `/`; the trader dashboard is at `/dashboard/`.

## Funding / adjusting a trader's balance (admin workflow)

New accounts open at a **zero** balance, so this is how you fund anyone:

1. Go to **Admin → Wallets**.
2. Open a trader's wallet (or use the **Adjust balance** button in the list).
3. Choose **Credit** or **Debit**, enter an amount and a reason, and apply.
4. The change appears immediately in the trader's wallet and in the ledger,
   tagged with your name.

## Project layout

| App | Responsibility |
|-----|----------------|
| `accounts` | Custom user model, auth, profile |
| `wallet`   | Virtual balance, append-only ledger, admin adjustments |
| `markets`  | Instruments, price feed (live + simulated) |
| `trading`  | Orders, positions, execution engine, P&L |
| `dashboard`| Trader-facing UI (portfolio, markets, trade ticket, history) |

## A note on scope

This is deliberately a **simulator for education**. It does not handle real
funds, real order routing, KYC/AML, or custody — those require licensing and a
regulated broker/custodian integration and are intentionally out of scope.
