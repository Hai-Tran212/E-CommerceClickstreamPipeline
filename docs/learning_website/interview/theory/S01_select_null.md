# S01 — SELECT, logic ba giá trị và CASE

**Trước bài:** [F03](F03_relational_model.md). **Tags:** `select`, `where`, `boolean-logic`, `three-valued-logic`, `null`, `distinct`, `case`.

SELECT chọn columns/expressions; WHERE lọc input rows. AND/OR không thay thế
parentheses: `AND` có precedence cao hơn `OR`, nên viết rõ grouping theo contract.
NULL so bằng`=` tạo UNKNOWN, không tạo TRUE kể cả `NULL=NULL`.

```text
condition             result       WHERE giữ?
1=1                   TRUE         Có
1=2                   FALSE        Không
NULL=1                UNKNOWN      Không
NOT(NULL=1)           UNKNOWN      Không
NULL IS NULL          TRUE         Có
TRUE OR UNKNOWN       TRUE         Có
FALSE AND UNKNOWN     FALSE        Không
```

```sql
-- sql-check: s01-three-valued-logic
WITH t(x) AS (VALUES (NULL),(1))
SELECT x, x=1, NOT(x=1), x IS NULL
FROM t ORDER BY x IS NOT NULL;
-- expected: [[null,null,null,1],[1,1,0,0]]
```

Ví dụ SQL ở đây được kiểm bằng SQLite, boolean hiển thị1/0. SQL dialect khác có
thể render TRUE/FALSE khác; semantic UNKNOWN mới là điều cần hiểu.

CASE kiểm branches theo thứ tự, lấy branch đầu TRUE; UNKNOWN không match WHEN.
Không có ELSE và không match thì trả NULL. Categories phải exhaustive và không
overlap theo yêu cầu, đặc biệt ở các ranh giới<= hoặc<.

```text
score: NULL, 49, 50
WHEN score>=50 THEN 'pass' ELSE 'other'
result: 'other','other','pass' → NULL đã bị gộp vào 'other' theo chính policy này.
Muốn 'missing': thêm WHEN score IS NULL trước.
```

DISTINCT loại duplicate **result tuples**, không tự phân biệt source events.
ORDER BY có ties cần tie-breaker nếu contract đòi deterministic exact order.
LIMIT không có ORDER BY không định nghĩa “top”.

**Checkpoint:** tự phân tích missing referee khác referee có một ID cụ thể; không
bỏ NULL khi yêu cầu giữ người chưa có referee. Bài: LC1757,584,595,1148,620,610.
Nguồn: [comparisons](https://www.postgresql.org/docs/16/functions-comparison.html),
[conditional expressions](https://www.postgresql.org/docs/16/functions-conditional.html).
