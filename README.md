# SlotEase

SlotEase is a multi-tenant appointment booking app for small clinics, salons and physio centres. Each business is a tenant. Customers book on a public page. The owner sees the day, the week, services and working hours.

Phone and WhatsApp notes lose the slot when two people ask for the same time. SlotEase only offers free times, and Postgres refuses a second active booking for that start.

## Architecture

```mermaid
flowchart LR
  customer[Customer phone] --> web[React booking page]
  owner[Owner] --> dash[React dashboard]
  web --> api[FastAPI]
  dash --> api
  api --> db[(PostgreSQL)]
  api --> mail[Resend or SMTP]
  api --> wa[WhatsApp click-to-chat]
```

- **Frontend** (`frontend/`): React, Vite and Tailwind. Public booking is `/book/:slug` (for example `/book/glow-salon`). The owner app is `/login`, `/signup` and `/dashboard`.
- **Backend** (`backend/`): FastAPI and SQLAlchemy. Owner routes read `business_id` from the signed-in user. They never trust a business id sent by the browser.
- **Database**: PostgreSQL. Six tables, listed below.
- **Mail**: optional. Set `RESEND_API_KEY` or `SMTP_HOST`. If neither is set, the booking still succeeds and the page returns a WhatsApp link.

Times on the booking page and the dashboard use `TIMEZONE` (default `Asia/Kolkata`).

## Database

| Table | Columns | Rule |
| --- | --- | --- |
| `businesses` | id, name, slug, phone, plan, created_at | `slug` is unique. One row per tenant. |
| `users` | id, business_id, email, password_hash, role | Email is unique. Passwords are bcrypt hashes. |
| `services` | id, business_id, name, duration_min, price | Price is whole rupees. |
| `working_hours` | id, business_id, weekday, open_time, close_time | Weekday is 0 Monday through 6 Sunday. One row per open day. |
| `customers` | id, business_id, name, phone | Unique phone per business. A repeat caller updates the name. |
| `appointments` | id, business_id, service_id, customer_id, start_time, end_time, status | Status is `booked`, `completed`, `cancelled` or `no_show`. |

`appointments` has a partial unique index on `(business_id, start_time)` where `status <> 'cancelled'`. Cancelled visits stay in the history and the time can be booked again. Any other status still occupies the slot, so the database itself rejects a second one.

Slots are the working-hours grid for that weekday, stepped by the service duration, excluding anything that overlaps an appointment that is not cancelled, and excluding times that have already started.

Booking takes a transaction-scoped advisory lock on the business, checks the slot again, then inserts. Two requests for the same start cannot both pass. If they do race past the check, the unique index raises and the API answers **409**.

```json
{
  "code": "SLOT_TAKEN",
  "message": "This slot was just booked. Please pick another time."
}
```

A successful booking is **201**:

```json
{
  "booking_id": 12,
  "message": "Your Haircut is booked for Wed 16 Dec, 10:00 AM. We'll see you at Glow Salon.",
  "whatsapp_url": "https://wa.me/919811100001?text=...",
  "payment_url": null
}
```

`payment_url` is null unless `PAYMENT_LINK_BASE` is set. See Stretch goals.

## API

Interactive docs: `http://127.0.0.1:8000/docs`

| Method | Path | Who | What |
| --- | --- | --- | --- |
| POST | `/auth/register` | public | Create a business and owner. Returns a JWT. |
| POST | `/auth/login` | owner | Email and password. Returns a JWT. |
| GET | `/auth/me` | owner | Current user and business. |
| GET | `/public/{slug}` | public | Name, phone, timezone. |
| GET | `/public/{slug}/services` | public | Services for that business. |
| GET | `/public/{slug}/slots?service_id=&date=` | public | Free slots for that day (`date` is `YYYY-MM-DD`). |
| POST | `/public/{slug}/book` | public | Create a booking. 201 or 409 `SLOT_TAKEN`. |
| POST | `/public/{slug}/bookings` | public | Alias of `/book`. |
| GET | `/appointments?date=` | owner | That day's appointments. Defaults to today. |
| GET | `/appointments/week?start=` | owner | Seven days from `start` (defaults to this Monday). |
| PATCH | `/appointments/{id}` | owner | Body `{ "status": "completed" }` or `no_show`, `cancelled`, `booked`. |
| GET | `/appointments/reminders?hours=2` | owner | Booked visits starting within the next N hours, with a WhatsApp reminder link. |
| GET, POST | `/services` | owner | List or add a service. |
| PATCH, DELETE | `/services/{id}` | owner | Edit, or delete if it has no appointments. |
| GET, PUT | `/working-hours` | owner | Replace the week's open days. Body `{ "hours": [{ "weekday": 0, "open_time": "10:00", "close_time": "19:00" }] }`. |
| GET | `/stats?from=&to=` | owner | Bookings, no-show rate, estimated revenue. |
| GET | `/health` | public | `{ "status": "ok" }`. |

Owner requests send `Authorization: Bearer <token>`.

Estimated revenue is the sum of service prices for `booked` and `completed` visits in the range. No-shows and cancellations are left out. No-show rate is no-shows divided by every visit that is not cancelled.

Register body:

```json
{
  "business_name": "Glow Salon",
  "slug": "glow-salon",
  "phone": "+919811100001",
  "email": "owner@glowsalon.example",
  "password": "GlowSalon123"
}
```

Book body:

```json
{
  "service_id": 1,
  "start": "2026-12-16T10:00:00+05:30",
  "customer_name": "Priya S",
  "customer_phone": "+919876543210"
}
```

`start` must be one of the slot values returned for that service and date, including the timezone offset.

## Demo data

`python -m app.seed` creates two tenants if Glow Salon is not already there. It is safe to run again.

| Business | Page | Email | Password |
| --- | --- | --- | --- |
| Glow Salon | `/book/glow-salon` | `owner@glowsalon.example` | `GlowSalon123` |
| City Physio | `/book/city-physio` | `physio@cityphysio.example` | `CityPhysio123` |

Glow Salon is open Monday–Saturday 10:00–19:00 with Haircut, Beard, Facial and Hair Spa, plus a full day of appointments for today. City Physio is a second tenant so you can check that one login cannot see the other.

These passwords are for the demo database only.

## Run it on Windows (PowerShell and VS Code)

Use Python 3.12. You need PostgreSQL listening on port 5432. Docker is the shortest way to get it:

```powershell
cd C:\path\to\SlotEase
copy .env.example .env
docker compose up -d db
```

If you already have PostgreSQL, create the role and database instead:

```powershell
psql -U postgres -c "CREATE USER slotease WITH PASSWORD 'slotease';"
psql -U postgres -c "CREATE DATABASE slotease OWNER slotease;"
```

The default `DATABASE_URL` in `.env.example` matches that user.

Backend, from a terminal in VS Code (`Terminal` → `New Terminal`):

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

If `Activate.ps1` is blocked, run this once in that terminal and try again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

`python -m uvicorn` uses the interpreter inside the venv. Run it from the `backend` folder so `app` imports.

In a second terminal, still in `backend` with the venv active:

```powershell
python -m app.seed
python -m pytest
```

Frontend, in a third terminal:

```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```

Open http://127.0.0.1:5173 . The API is http://127.0.0.1:8000 and the docs are http://127.0.0.1:8000/docs .

In VS Code, choose the interpreter `backend\.venv\Scripts\python.exe` (`Python: Select Interpreter`). The launch config **SlotEase API** starts uvicorn the same way, with the working directory set to `backend`.

## Docker Compose

From the repo root, with Docker Desktop running:

```powershell
copy .env.example .env
docker compose up --build
```

- App: http://localhost:5173
- API: http://localhost:8000
- Postgres: `localhost:5432` (user `slotease`, password `slotease`, database `slotease`)

The API container creates the tables and loads the demo data on startup (`SEED_ON_STARTUP=true`). Change `JWT_SECRET` in `.env` before this is anything but a demo.

To seed again by hand:

```powershell
docker compose run --rm -e SEED_ON_STARTUP=false backend python -m app.seed
```

## Tests

From `backend` with the venv active and Postgres running:

```powershell
python -m pytest
python -m pip check
```

Pytest creates and wipes `slotease_test` on `127.0.0.1`. It does not touch the demo database. Create that database once if it is missing:

```powershell
psql -U postgres -c "CREATE DATABASE slotease_test OWNER slotease;"
```

Frontend, from `frontend`:

```powershell
npm run typecheck
npm run build
```

The done checklist maps to these tests:

| Check | Test |
| --- | --- |
| Two bookings of the same slot at the same time: one 201, one 409 | `test_two_concurrent_bookings_one_wins_one_409` (five real races against Postgres) |
| The database unique index rejects a second row | `test_database_unique_index_rejects_second_insert` |
| A different start that overlaps still loses, while the first transaction holds the lock | `test_overlapping_slot_under_lock_returns_409` |
| Logged in as A, you cannot read or change B | `test_owner_cannot_read_or_change_another_business` |
| Slots follow hours, duration and existing bookings | `test_slots_follow_working_hours_duration_and_bookings`, `test_booked_slot_is_removed_overlap_blocks_other_service_and_cancel_frees_it` |
| Passwords are bcrypt hashes | `test_register_login_and_password_is_bcrypt` |
| Confirmation message and WhatsApp link, even if email throws | `test_second_booking_same_slot_is_409`, `test_email_failure_does_not_fail_booking` |

## Deploy

Keep secrets in the host's environment, not in git. `.env.example` lists every variable. `.env` is gitignored.

**Frontend on Vercel**

- Root directory: `frontend`
- Build command: `npm run build`
- Output: `dist`
- Environment: `VITE_API_URL=https://your-api.example.com` (set it before the build; Vite bakes it in)

**Backend on Render or a VPS**

- Python 3.12
- Build: `pip install -r requirements.txt` from `backend`
- Start: `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Set `DATABASE_URL`, `JWT_SECRET` and `CORS_ORIGINS` (your Vercel origin).
- Run `python -m app.seed` once if you want the demo tenants.

**Postgres on Supabase or Neon**

Copy the connection string into `DATABASE_URL`. Use the SQLAlchemy driver prefix `postgresql+psycopg://`. If the provider gives `postgresql://`, change the scheme to `postgresql+psycopg://` and keep `sslmode=require` if they require SSL.

Example:

```text
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/neondb?sslmode=require
```

Point the Vercel app at the API URL, and set `CORS_ORIGINS` to the Vercel URL.

## Stretch goals

Both are optional and off unless you opt in.

- **Reminders.** `GET /appointments/reminders?hours=2` lists booked visits starting in that window and a `wa.me` link with the reminder text. Point a cron job or a button at it. There is no always-on scheduler in this repo.
- **Payments.** Set `PAYMENT_LINK_BASE` to a URL prefix. Each booking response then includes `payment_url` of `{PAYMENT_LINK_BASE}/{booking_id}`. SlotEase does not charge cards. Your own checkout lives at that URL.

## Project layout

```text
backend/app          API, models, slot math, booking lock, seed
backend/tests        Pytest, including the Postgres concurrency tests
frontend/src         Booking page and owner dashboard
docker-compose.yml   Postgres, API and the built web app
.env.example         Every secret and setting, with local defaults
```
