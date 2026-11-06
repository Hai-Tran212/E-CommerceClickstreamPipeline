CREATE INDEX IF NOT EXISTS sales_cursor
ON source.sales_transactions (available_at, source_record_id);

CREATE INDEX IF NOT EXISTS customers_cursor
ON source.customers (updated_at, customer_id);
