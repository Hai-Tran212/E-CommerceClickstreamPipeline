CREATE SCHEMA IF NOT EXISTS source;

CREATE TABLE IF NOT EXISTS source.customers (
    customer_id TEXT PRIMARY KEY,
    fn TEXT,
    active TEXT,
    club_member_status TEXT,
    fashion_news_frequency TEXT,
    age TEXT,
    postal_code TEXT,
    updated_at TIMESTAMPTZ NOT NULL,
    replay_batch_id TEXT NOT NULL
);

COMMENT ON COLUMN source.customers.fn IS
    'Raw CSV field FN. Preserve blanks and strings; not a verified boolean.';
COMMENT ON COLUMN source.customers.active IS
    'Raw CSV field Active. Preserve blanks and strings; not a verified boolean.';
COMMENT ON COLUMN source.customers.updated_at IS
    'Simulated publication timestamp, not genuine customer change history.';
