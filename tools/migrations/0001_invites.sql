-- Group invites. Apply to D1 database akc-accounts (binding DB) before deploying the Worker.
-- Local:  wrangler d1 migrations apply akc-accounts --local --config tools/wrangler.toml
-- Launch: wrangler d1 migrations apply akc-accounts --remote --config tools/wrangler.toml
-- Do not run this against production until the owner chooses to launch.

CREATE TABLE IF NOT EXISTS invites (
  id TEXT PRIMARY KEY,
  manage_hash TEXT NOT NULL UNIQUE,
  account_id TEXT,
  camp_slug TEXT NOT NULL,
  camp_name TEXT NOT NULL,
  week_start TEXT NOT NULL,
  week_end TEXT NOT NULL,
  days TEXT NOT NULL,
  byday TEXT NOT NULL,
  hours_start TEXT,
  hours_end TEXT,
  hours_year INTEGER,
  area TEXT NOT NULL,
  price_week TEXT,
  price_note TEXT,
  source_url TEXT NOT NULL,
  last_checked TEXT,
  organizer_name TEXT NOT NULL,
  note TEXT,
  closed INTEGER NOT NULL DEFAULT 0,
  purged INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL,
  expires_on TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS invite_rsvps (
  id TEXT PRIMARY KEY,
  invite_id TEXT NOT NULL,
  name TEXT NOT NULL,
  status TEXT NOT NULL,
  kids INTEGER,
  created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS invite_rsvps_invite ON invite_rsvps(invite_id, created_at);

CREATE TABLE IF NOT EXISTS invite_rate (
  ip_hash TEXT NOT NULL,
  kind TEXT NOT NULL,
  at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS invite_rate_lookup ON invite_rate(ip_hash, kind, at);
