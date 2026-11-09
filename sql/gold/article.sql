SELECT a.article_key, a.article_id, a.prod_name,
       COUNT(*) AS transaction_lines, SUM(f.sales_value) AS sales_value,
       COUNT(DISTINCT CASE WHEN f.customer_key <> -1 THEN f.customer_key END)
           AS known_purchasing_customers,
       SUM(f.sales_value) / NULLIF(COUNT(*), 0) AS average_line_value
FROM gold_selected_sales f JOIN gold_dim_articles a ON f.article_key = a.article_key
GROUP BY a.article_key, a.article_id, a.prod_name
ORDER BY a.article_key
