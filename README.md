# Stayscape Alwar — College Demo Hotel Booking Platform

A full-stack hotel booking website for **Alwar, Rajasthan**, built as a
**college project / demo only**.

> **DEMO ONLY** — All hotels, rooms, users, bookings, prices, offers and
> payments are simulated sample data. No real personal information is
> collected, no real payment gateway is integrated, and no real hotel
> reservations are made.

## Technology Stack

| Layer        | Technology                                  |
|--------------|---------------------------------------------|
| Frontend     | HTML5, CSS3, Vanilla JavaScript             |
| Backend      | Python FastAPI                              |
| Database     | PostgreSQL (SQLAlchemy ORM)                 |
| Auth         | JWT + bcrypt password hashing               |
| Payments     | **Simulated** payment flow (Razorpay-style) |
| Maps         | OpenStreetMap (Leaflet) — demo coordinates  |

---

## How to Run & Test

### Prerequisites
- Python 3.12+ (tested on 3.14)
- PostgreSQL 14+ running locally

### 1. One-time setup

```bash
cd stayscape-alwar
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# database (run once)
psql -d postgres -c "CREATE ROLE stayscape LOGIN PASSWORD 'stayscape';"
psql -d postgres -c "CREATE DATABASE stayscape_alwar OWNER stayscape;"

cp backend/.env.example backend/.env   # then edit DATABASE_URL / JWT_SECRET if needed
```

### 2. Seed demo data (12 hotels, 29 rooms, coupons, sample bookings)

```bash
cd backend
python -m seed.seed_data
```

### 3. Start the server

```bash
uvicorn app.main:app --reload --port 8000
```

### 4. Open the site

| Page | URL |
|------|-----|
| Landing | http://localhost:8000/ |
| Hotels + map | http://localhost:8000/pages/hotels.html |
| Hotel detail | http://localhost:8000/pages/hotel.html?id=1 |
| Booking (simulated payment) | http://localhost:8000/pages/booking.html?room=1\&hotel=1 |
| Login / Register | http://localhost:8000/pages/login.html |
| User dashboard | http://localhost:8000/pages/dashboard.html |
| Admin dashboard | http://localhost:8000/pages/admin.html |
| API health | http://localhost:8000/api/health |
| Swagger docs | http://localhost:8000/api/docs |

### Demo credentials

| Role  | Email | Password |
|-------|-------|----------|
| User  | `demo@stayscape.demo` | `Demo@123` |
| Admin | `admin@stayscape.demo` | `Admin@123` |

Demo coupons: `WELCOME10`, `FESTIVE15`, `STUDENT20`

> ⚠️ **DEMO ONLY** — sample hotels/users/payments; the checkout simulates
> success/failure and is clearly labelled. No real gateway or reservations.

### Test checklist (Step 13)

- [x] `/api/health` → `status: ok`
- [x] Unknown `/api/*` → JSON 404 envelope
- [x] Register → login → `/auth/me` (JWT protected)
- [x] Validation errors → field-level JSON
- [x] Hotels: search, category/price/rating filter, sort, pagination
- [x] Availability + coupon quote (WELCOME10 → 10% off)
- [x] Booking create → simulated checkout → receipt
- [x] Booking cancel → demo refund
- [x] Wishlist add/remove
- [x] Forgot/reset password (demo token, no email)
- [x] Admin stats, hotel/room CRUD, status change, users, payments
- [x] Non-admin blocked from `/api/admin/*` (403)
- [x] Browser: landing, listing, detail, login→dashboard, admin — zero console errors

---

## Project Folder Structure

```
stayscape-alwar/
│
├── README.md                     ← This file: structure + how to run
├── requirements.txt              ← All Python dependencies (pinned versions)
├── .gitignore                    ← Files/folders Git should ignore
├── venv/                         ← Python virtual environment (auto-generated)
│
├── backend/                      ← All Python / FastAPI server code
│   ├── .env                      ← Local secrets & config (never commit)
│   ├── .env.example              ← Template for .env (safe to commit)
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py               ← create_app() factory: CORS, logging, errors, routers, static frontend
│   │   ├── core/                 ← Cross-cutting config & security
│   │   │   ├── __init__.py
│   │   │   ├── config.py         ← Reads .env into typed settings
│   │   │   ├── logging_config.py ← One consistent log format for the whole server
│   │   │   ├── exceptions.py     ← Custom exceptions + global JSON error handlers
│   │   │   ├── security.py       ← (Step 4) password hashing + JWT encode/decode
│   │   │   └── deps.py           ← (Step 4) FastAPI dependencies (get current user, admin)
│   │   ├── db/                   ← Database engine & session (Step 3)
│   │   ├── models/               ← SQLAlchemy table models (Step 3)
│   │   ├── schemas/              ← Pydantic request/response validation
│   │   │   └── common.py         ← Success / error / paginated response envelopes
│   │   ├── api/
│   │   │   ├── router.py         ← Aggregates all feature routers under /api
│   │   │   └── routes/           ← One file per feature router (Steps 4–12)
│   │   ├── services/             ← Business logic (availability, pricing, payments)
│   │   └── utils/                ← Helper functions (emails, tokens, constants)
│   ├── seed/                     ← Sample Alwar hotel data scripts (Step 5)
│   └── tests/                    ← pytest API tests (Step 13)
│
├── frontend/                     ← Static site served by FastAPI at "/"
│   ├── index.html                ← Landing page
│   ├── css/                      ← Stylesheets (main.css, dark-mode…)
│   ├── js/                       ← JavaScript modules (api.js, auth.js…)
│   ├── pages/                    ← Separate HTML pages (hotels, booking, admin…)
│   └── assets/                   ← Images, icons, fonts
│
└── database/                     ← Raw SQL schema + seed data (reference/backup)
    ├── schema.sql                ← Complete PostgreSQL schema
    └── seed.sql                  ← Sample Alwar hotels/rooms/users
```

### Purpose of each key file

| File | Purpose |
|------|---------|
| `backend/app/main.py` | `create_app()` factory: CORS, request logging, error handlers, API router, static frontend. |
| `backend/app/core/config.py` | Loads `.env` into a typed `Settings` object (DB URL, JWT secret, demo flags). |
| `backend/app/core/logging_config.py` | Single log format for the whole server (`time | level | logger | message`). |
| `backend/app/core/exceptions.py` | `NotFoundError`, `UnauthorizedError`… + global handlers returning one JSON error shape. |
| `backend/app/core/security.py` | Hashes/verifies passwords (bcrypt) and creates/validates JWT tokens. |
| `backend/app/core/deps.py` | Reusable dependencies: `get_current_user`, `get_admin_user`. |
| `backend/app/db/session.py` | Creates the SQLAlchemy engine and per-request DB session. |
| `backend/app/models/*.py` | One class per database table (users, hotels, rooms, bookings, …). |
| `backend/app/schemas/*.py` | Pydantic models that validate and document every API payload. |
| `backend/app/api/router.py` | Single place where every feature router is mounted under `/api`; unknown API paths return a JSON 404. |
| `backend/app/api/routes/*.py` | HTTP endpoints grouped by feature (`auth.py`, `hotels.py`, `bookings.py`…). |
| `backend/app/schemas/common.py` | Standard `success`/`error`/paginated response envelopes used by all endpoints. |
| `backend/app/services/*.py` | Business rules: room availability, price totals, demo payment logic. |
| `backend/seed/` | Inserts realistic sample hotels of Alwar (demo data only). |
| `frontend/js/api.js` | Single place that calls the backend (`fetch` wrapper + JWT header). |
| `database/schema.sql` | Full SQL you can run directly in `psql` (also created by the ORM). |

---

## How to Run & Test (Step 1)

### Prerequisites
- Python 3.10+
- PostgreSQL 14+ running locally (needed from **Step 3** onward; not needed for Step 1)

### 1. Create virtual environment & install dependencies

```bash
cd stayscape-alwar
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

> Tested with **Python 3.14** (macOS). The PostgreSQL driver is **psycopg 3**
> (`psycopg[binary]`), which ships prebuilt wheels for modern Python — no
> `pg_config` or compiler needed.

### 2. Configure environment

```bash
cp backend/.env.example backend/.env
# then edit backend/.env — set DATABASE_URL and a random JWT_SECRET
```

### 3. Start the server

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### 4. Test it

| Check | URL | Expected result |
|-------|-----|-----------------|
| API health | http://localhost:8000/api/health | `{"status":"ok", ...}` |
| API docs | http://localhost:8000/api/docs | Swagger UI |
| Frontend | http://localhost:8000/ | Stayscape Alwar placeholder page |

**Step 1 is complete when** `/api/health` returns `status: ok` and the
landing page loads.

### Step 2 verification (backend setup)

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

| Check | URL / request | Expected result |
|-------|---------------|-----------------|
| Health | GET http://localhost:8000/api/health | `{"status":"ok", "demo_only":true, ...}` |
| JSON 404 | GET http://localhost:8000/api/anything | `{"success":false,"error":{"code":"not_found",...}}` |
| Request log | terminal | one line per request: `GET /api/health → 200 (2.1 ms)` |
| Swagger | http://localhost:8000/api/docs | docs list `/api/health` |

Then move to **Step 3: Database connection and tables**.

---

## Roadmap

1. ✅ Project folder structure
2. ✅ Backend setup
3. ✅ Database connection and tables
4. ✅ Authentication system
5. ✅ Hotel listing and search
6. ✅ Hotel details and room management
7. ✅ Interactive map (OpenStreetMap/Leaflet + GPS + directions)
8. ✅ Wishlist
9. ✅ Complete booking system (availability, coupons, cancel, history)
10. ✅ Simulated payment flow (no real gateway — demo labels everywhere)
11. ✅ User dashboard (bookings, receipts, wishlist, profile)
12. ✅ Admin dashboard (stats, charts, CRUD, users, payments)
13. ✅ Testing and debugging (API + browser checklist above)
14. ⬜ Final deployment
3. ⬜ Database connection and tables
4. ⬜ Authentication system
5. ⬜ Hotel listing and search
6. ⬜ Hotel details and room management
7. ⬜ Interactive map
8. ⬜ Wishlist
9. ⬜ Complete booking system
10. ⬜ Simulated payment flow
11. ⬜ User dashboard
12. ⬜ Admin dashboard
13. ⬜ Testing and debugging
14. ⬜ Final deployment
