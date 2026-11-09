-- Known articles only; Unknown still contributes to summary Sales Value.
-- DENSE_RANK ties share position; ROW_NUMBER uses article_key as stable tie-breaker
-- inside this complete release. Aggregate before both window calculations.
WITH article_totals AS (
    SELECT d.year, d.month, f.article_key, SUM(f.sales_value) AS sales_value
    FROM gold_selected_sales f JOIN gold_dim_dates d ON f.date_key = d.date_key
    WHERE f.article_key <> -1
    GROUP BY d.year, d.month, f.article_key
), ranked AS (
    SELECT year, month, article_key, sales_value,
           DENSE_RANK() OVER (
               PARTITION BY year, month ORDER BY sales_value DESC
           ) AS sales_rank,
           ROW_NUMBER() OVER (
               PARTITION BY year, month ORDER BY sales_value DESC, article_key ASC
           ) AS row_position
    FROM article_totals
)
SELECT r.*, a.article_id, a.prod_name
FROM ranked r JOIN gold_dim_articles a ON r.article_key = a.article_key
ORDER BY r.year, r.month, r.sales_rank, r.article_key
