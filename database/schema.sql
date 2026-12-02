-- ============================================================
-- Stayscape Alwar — PostgreSQL schema (college demo)
-- Mirrors the SQLAlchemy models in backend/app/models/
-- The app creates these tables automatically at startup
-- (Base.metadata.create_all). This file is provided as the
-- standalone SQL reference required for the project report.
--
-- Run manually if needed:
--   psql -U stayscape -d stayscape_alwar -f database/schema.sql
-- ============================================================

-- ---------- users ----------
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,          -- bcrypt — never plain text
    full_name     VARCHAR(120) NOT NULL,
    phone         VARCHAR(20),
    role          VARCHAR(10) NOT NULL DEFAULT 'user',   -- user | admin
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_users_email ON users (email);

-- ---------- password reset tokens ----------
CREATE TABLE IF NOT EXISTS password_reset_tokens (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token      VARCHAR(64) NOT NULL UNIQUE,
    expires_at TIMESTAMP NOT NULL,
    used       BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT now()
);

-- ---------- hotels ----------
CREATE TABLE IF NOT EXISTS hotels (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(160) NOT NULL,
    slug        VARCHAR(180) NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    category    VARCHAR(20) NOT NULL DEFAULT 'budget',  -- budget | mid-range | heritage | resort
    address     VARCHAR(255) NOT NULL DEFAULT '',
    city        VARCHAR(80)  NOT NULL DEFAULT 'Alwar',
    state       VARCHAR(80)  NOT NULL DEFAULT 'Rajasthan',
    latitude    DOUBLE PRECISION NOT NULL DEFAULT 27.5530,
    longitude   DOUBLE PRECISION NOT NULL DEFAULT 76.6346,
    rating      DOUBLE PRECISION NOT NULL DEFAULT 0,
    review_count INTEGER NOT NULL DEFAULT 0,
    image       VARCHAR(500) NOT NULL DEFAULT '',
    images      JSON,
    amenities   JSON,
    is_featured BOOLEAN NOT NULL DEFAULT FALSE,
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_hotels_name ON hotels (name);
CREATE INDEX IF NOT EXISTS idx_hotels_category ON hotels (category);

-- ---------- rooms ----------
CREATE TABLE IF NOT EXISTS rooms (
    id              SERIAL PRIMARY KEY,
    hotel_id        INTEGER NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
    name            VARCHAR(120) NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    price_per_night DOUBLE PRECISION NOT NULL,
    capacity        INTEGER NOT NULL DEFAULT 2,
    bed_type        VARCHAR(60) NOT NULL DEFAULT '1 King Bed',
    total_rooms     INTEGER NOT NULL DEFAULT 10,
    image           VARCHAR(500) NOT NULL DEFAULT '',
    amenities       JSON,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE INDEX IF NOT EXISTS idx_rooms_hotel ON rooms (hotel_id);

-- ---------- reviews ----------
CREATE TABLE IF NOT EXISTS reviews (
    id         SERIAL PRIMARY KEY,
    hotel_id   INTEGER NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    rating     INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment    TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT now()
);

-- ---------- bookings ----------
CREATE TABLE IF NOT EXISTS bookings (
    id              SERIAL PRIMARY KEY,
    reference       VARCHAR(20) NOT NULL UNIQUE,     -- e.g. SA-2026-0001
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    hotel_id        INTEGER NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
    room_id         INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    check_in        TIMESTAMP NOT NULL,
    check_out       TIMESTAMP NOT NULL,
    nights          INTEGER NOT NULL DEFAULT 1,
    guests          INTEGER NOT NULL DEFAULT 1,
    rooms_count     INTEGER NOT NULL DEFAULT 1,
    total_amount    DOUBLE PRECISION NOT NULL DEFAULT 0,
    coupon_code     VARCHAR(30),
    discount_amount DOUBLE PRECISION NOT NULL DEFAULT 0,
    status          VARCHAR(20) NOT NULL DEFAULT 'pending',  -- pending|confirmed|cancelled|completed
    special_requests VARCHAR(500),
    created_at      TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings (user_id);
CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings (status);

-- ---------- payments (SIMULATED — demo only) ----------
CREATE TABLE IF NOT EXISTS payments (
    id             SERIAL PRIMARY KEY,
    booking_id     INTEGER NOT NULL UNIQUE REFERENCES bookings(id) ON DELETE CASCADE,
    amount         DOUBLE PRECISION NOT NULL,
    currency       VARCHAR(10) NOT NULL DEFAULT 'INR',
    method         VARCHAR(30) NOT NULL DEFAULT 'upi',   -- upi | card | netbanking
    status         VARCHAR(30) NOT NULL DEFAULT 'created',
    transaction_id VARCHAR(60) NOT NULL UNIQUE,           -- fake demo id
    demo_only      BOOLEAN NOT NULL DEFAULT TRUE,         -- ALWAYS TRUE
    created_at     TIMESTAMP NOT NULL DEFAULT now()
);

-- ---------- coupons (demo discounts) ----------
CREATE TABLE IF NOT EXISTS coupons (
    id               SERIAL PRIMARY KEY,
    code             VARCHAR(30) NOT NULL UNIQUE,
    discount_percent DOUBLE PRECISION NOT NULL,
    max_discount     DOUBLE PRECISION NOT NULL DEFAULT 1000,
    min_amount       DOUBLE PRECISION NOT NULL DEFAULT 0,
    is_active        BOOLEAN NOT NULL DEFAULT TRUE,
    description      VARCHAR(200) NOT NULL DEFAULT 'Demo coupon'
);

-- ---------- wishlist ----------
CREATE TABLE IF NOT EXISTS wishlist (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    hotel_id   INTEGER NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    CONSTRAINT uq_wishlist_user_hotel UNIQUE (user_id, hotel_id)
);
