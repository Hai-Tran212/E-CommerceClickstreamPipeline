SELECT c.channel_code, c.channel_label,
       COUNT(*) AS transaction_lines, SUM(f.sales_value) AS sales_value,
       COUNT(DISTINCT CASE WHEN f.customer_key <> -1 THEN f.customer_key END)
           AS known_purchasing_customers,
       SUM(f.sales_value) / NULLIF(COUNT(*), 0) AS average_line_value
FROM gold_selected_sales f JOIN gold_dim_channels c ON f.channel_key = c.channel_key
GROUP BY c.channel_code, c.channel_label
ORDER BY c.channel_code
