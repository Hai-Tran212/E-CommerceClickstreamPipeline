SELECT COUNT(*) AS transaction_lines,
       COALESCE(SUM(sales_value), CAST(0 AS DECIMAL(38,21))) AS sales_value,
       COUNT(DISTINCT CASE WHEN customer_key <> -1 THEN customer_key END)
           AS known_purchasing_customers,
       SUM(sales_value) / NULLIF(COUNT(*), 0) AS average_line_value
FROM gold_selected_sales
