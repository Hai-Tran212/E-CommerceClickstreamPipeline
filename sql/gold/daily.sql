SELECT d.full_date, d.year, d.month, d.quarter,
       COUNT(*) AS transaction_lines, SUM(f.sales_value) AS sales_value,
       COUNT(DISTINCT CASE WHEN f.customer_key <> -1 THEN f.customer_key END)
           AS known_purchasing_customers,
       SUM(f.sales_value) / NULLIF(COUNT(*), 0) AS average_line_value
FROM gold_selected_sales f JOIN gold_dim_dates d ON f.date_key = d.date_key
GROUP BY d.full_date, d.year, d.month, d.quarter
ORDER BY d.full_date
