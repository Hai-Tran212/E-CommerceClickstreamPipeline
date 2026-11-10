# S06 — Set operations, strings và dialect contract

**Trước bài:** S01–S05. **Tags:** `union`, `union-all`, `string`, `string-aggregation`, `pattern-matching`, `regex`, `case`.

UNION loại duplicate output tuples; UNION ALL giữ multiplicity. Set operation
cần compatible column counts/types; column names không tự nối theo tên.

```sql
-- sql-check: s06-union-all
WITH a(x) AS (VALUES (1),(1)), b(x) AS (VALUES (1),(2)),
combined AS (SELECT x FROM a UNION ALL SELECT x FROM b)
SELECT x,COUNT(*) FROM combined GROUP BY x ORDER BY x;
-- expected: [[1,3],[2,1]]
```

Friend graph: khi mỗi record là một accepted undirected pair, hai endpoints
đều góp một incidence. UNION ALL phù hợp; dùng UNION có thể xóa occurrences hợp
lệ. Duplicate edge contract cần được xác định độc lập.

LIKE là pattern: `%` là0+ characters, `_` là đúng1 character, không phải regex.
Literal underscore/percent cần escaping theo dialect. Email hoặc condition code
prefix phải nói ranh giới token và case sensitivity, không chỉ tìm substring.

```text
Tìm condition prefix "DIAB1" đầu token:
"DIAB100"          match theo prefix requirement
"XDIAB100"         không match nếu chỉ đứng giữa token
"OTHER DIAB100"    match nếu spaces là separators theo contract
```

| Việc | PostgreSQL | SQLite local |
|---|---|---|
| Row ranking, explicit ROWS frame | Có | Có nếu version hỗ trợ windows |
| Date difference | DATE subtraction/INTERVAL theo type | `julianday(a)-julianday(b)` trong toy fixture |
| Ordered string aggregation | `string_agg` với ORDER BY | `group_concat`; capabilities phụ thuộc SQLite version |
| Regex | `~`, `~*` và regex functions | REGEXP cần registered function; không mặc định có engine |
| Exact decimals | NUMERIC hỗ trợ precision/scale | NUMERIC affinity không biến SQLite thành exact-decimal engine |
| Integer division | Phụ thuộc operand types | Integer operands có thể cho integer result |

LeetCode có thể cho chọn MySQL/PostgreSQL hoặc dialect khác; phải kiểm trang bài.
`IF`, `DATEDIFF`, `DATE_ADD`, `GROUP_CONCAT` không phải portable SQL core dùng
nguyên xi ở mọi engine. Bộ local chỉ chấm dialect đã khai báo và fixtures tự viết.
String aggregation phải định nghĩa duplicate/order/NULL policy; không dựa vào
thứ tự rows tình cờ từ một subquery hoặc current query plan.

**Checkpoint:** ghi engine/version, type của value và output order trong challenge.
Bài: LC1789,1907,1341,602,1667,1527,1484,1517.
Nguồn: [SQLite types](https://www.sqlite.org/datatype3.html),
[SQLite expressions](https://www.sqlite.org/lang_expr.html),
[PostgreSQL string functions](https://www.postgresql.org/docs/16/functions-string.html).
