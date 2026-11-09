-- Date/article filters already apply once in gold_selected_sales.
-- Channel presentation filters apply AFTER this query, preserving the denominator.
WITH channel_totals AS (
    SELECT channel_key, SUM(sales_value) AS sales_value
    FROM gold_selected_sales GROUP BY channel_key
), denominator AS (
    SELECT SUM(sales_value) AS total_value FROM gold_selected_sales
)
SELECT c.channel_key, c.channel_code, c.channel_label, t.sales_value,
       d.total_value AS denominator_sales_value,
       t.sales_value / NULLIF(d.total_value, 0) AS channel_share
FROM channel_totals t
JOIN gold_dim_channels c ON t.channel_key = c.channel_key
CROSS JOIN denominator d
ORDER BY c.channel_key
