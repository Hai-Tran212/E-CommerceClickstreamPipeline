CREATE SCHEMA IF NOT EXISTS source;

CREATE TABLE IF NOT EXISTS source.sales_transactions (
    source_record_id TEXT PRIMARY KEY,
    t_dat TEXT,
    customer_id TEXT,
    article_id TEXT,
    price TEXT,
    sales_channel_id TEXT,
    available_at TIMESTAMPTZ NOT NULL,
    replay_batch_id TEXT NOT NULL,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL
);
