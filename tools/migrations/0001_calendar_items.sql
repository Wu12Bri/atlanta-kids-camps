-- Saved calendar picks: a published camp week or a custom date.
-- Backward-compatible: does not change accounts, sessions, or saved_camps.
-- Apply locally with wrangler before reviewing. Do not apply to production until launch.
--   npx wrangler d1 migrations apply akc-accounts --local --config tools/wrangler.toml

CREATE TABLE IF NOT EXISTS calendar_items (
  id TEXT PRIMARY KEY,
  account_id TEXT NOT NULL,
  item_type TEXT NOT NULL DEFAULT 'camp',
  handoff TEXT NOT NULL DEFAULT 'camp',
  camp TEXT,
  camp_slug TEXT,
  title TEXT NOT NULL,
  start_date TEXT NOT NULL,
  end_date TEXT,
  label TEXT,
  source TEXT NOT NULL DEFAULT 'custom',
  created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS calendar_items_account ON calendar_items(account_id, start_date);
