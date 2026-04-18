# FlipEngine

Full-stack **Retail Clearance Arbitrage Bot** for sourcing clearance deals,
cross-referencing them against Amazon (Keepa) and eBay sold comps, auto-listing
purchased inventory on eBay, tracking Facebook Marketplace listings, and
escalating unsold inventory to Amazon FBA after a 14-day sell window.

> This system is a sourcing + listing assistant. It never auto-purchases from
> retailers — the human operator always makes the purchase decision. Keep your
> receipts, respect gated brands, and honor the first-sale doctrine.

## Stack

- **Backend** — Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Celery (Redis broker).
- **Database** — PostgreSQL 16.
- **Scrapers** — `httpx` + `selectolax` with rate limiting and UA rotation.
- **Integrations** — Keepa API, eBay REST APIs (Inventory/Browse/Fulfillment),
  Amazon SP-API (eligibility + inbound plans), Telegram Bot.
- **Frontend** — React 18 + TypeScript, Tailwind, TanStack Query, Recharts.
- **Orchestration** — Docker Compose (api + worker + beat + frontend + postgres + redis).

## Quickstart

```bash
cp .env.example .env
# edit .env and fill in API credentials (see "API keys" below)

docker compose up --build
# in another terminal, apply DB migrations:
docker compose exec api alembic upgrade head
```

Open http://localhost:3000 for the dashboard and http://localhost:8000/docs for
the FastAPI interactive docs.

## API keys you need

| Service            | Where to sign up                                              | Notes                                                                                 |
| ------------------ | ------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| **Keepa**          | <https://keepa.com/#!api>                                     | $17/mo plan works; each product lookup burns 1 token.                                 |
| **eBay Developer** | <https://developer.ebay.com/my/keys>                          | Need a User Access Token via the Authorization Code Grant flow.                       |
| **Amazon SP-API**  | <https://sellercentral.amazon.com/sellingpartner/developerconsole> | Requires a Professional Seller account ($39.99/mo) and an approved LWA app.       |
| **Telegram Bot**   | `@BotFather` on Telegram                                      | Message the bot, then call `/getUpdates` to find your `chat_id`.                      |

Fill the matching env vars in `.env`, then use **Settings → Test connections**
on the dashboard to verify each integration.

## System flow

1. Celery beat runs the scraper suite every 4 hours (6am–10pm local).
2. For each new deal, FlipEngine:
   - upserts a `Product` row (keyed on UPC),
   - queries Keepa for Amazon price history + sales rank,
   - queries the eBay Browse API for comparable active/sold listings,
   - computes eBay and FBA profit + ROI,
   - scores the deal 0–100 and chooses `ebay_first`, `fba_direct`, or `skip`,
   - sends a Telegram alert for anything ≥ 60/100.
3. The operator hits **Buy** on the dashboard or Telegram. This creates an
   `Inventory` row and writes a `purchase` entry to the profit ledger.
4. From the Inventory page, one click lists the item on eBay via the Inventory
   API. The same click starts the 14-day sell-by clock.
5. The `monitor_ebay_listings` task (every 6h) pulls watcher / view counts,
   detects sales, and writes sale + fee entries to the ledger.
6. On day 10 of an active listing with watchers but no sale, `auto_price_drop`
   drops the price 15%. On day 13, Telegram sends an escalation warning.
7. On day 14, `check_escalation_deadlines` ends the eBay listing and moves the
   inventory to `sent_to_fba`. The operator groups escalated items into FBA
   shipments from the dashboard; the planner generates a prep checklist.
8. The **Analytics** page breaks down profit by platform / category and shows
   the ROI distribution.

## Project layout

```
.
├── backend/
│   ├── app/
│   │   ├── main.py            FastAPI entry point
│   │   ├── celery_app.py      Celery + beat schedule
│   │   ├── config.py          pydantic-settings loader
│   │   ├── database.py        SQLAlchemy engine + session
│   │   ├── models/            ORM models
│   │   ├── schemas/           Pydantic I/O schemas
│   │   ├── api/               FastAPI routers
│   │   ├── scrapers/          Retailer scrapers
│   │   ├── analysis/          Keepa, profit calc, deal scorer, matcher
│   │   ├── ebay/              eBay client, lister, monitor
│   │   ├── marketplace/       FB Marketplace tracker
│   │   ├── fba/               SP-API client, planner, eligibility
│   │   ├── notifications/     Telegram bot
│   │   └── tasks/             Celery tasks
│   ├── alembic/               Migrations
│   └── tests/                 pytest suite
└── frontend/
    └── src/
        ├── api/               Axios client + types
        ├── components/        Shared UI
        ├── hooks/             Query hooks
        └── pages/             Dashboard / Deals / Inventory / Listings / FBA / Analytics / Settings
```

## Development

### Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
celery -A app.celery_app.celery_app worker --loglevel=info
celery -A app.celery_app.celery_app beat --loglevel=info
pytest
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Creating a new migration

```bash
docker compose exec api alembic revision --autogenerate -m "add foo column"
docker compose exec api alembic upgrade head
```

## Legality & safety

Retail arbitrage is legal in the US under the first-sale doctrine, but:

- **Never auto-buy** from retailers — the bot only surfaces deals. Auto-buying
  gets accounts banned and creates liability.
- **Keep receipts**. Upload receipt images alongside each purchase; Amazon
  sometimes asks for proof of purchase when a listing is challenged.
- **Respect gated brands**. Use the SP-API eligibility endpoint before moving
  any item to FBA; if gated, keep it on eBay.
- **Don’t misrepresent condition** — items marked `new` must be truly new.
- **Respect retailer robots.txt** in scrapers. The shipped scrapers throttle
  requests (2–5 s delays) and rotate user agents. If a retailer blocks you,
  stop — don’t escalate.

## License

MIT.
