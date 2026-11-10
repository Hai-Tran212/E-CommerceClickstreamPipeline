# S05 — Frames, LAG/LEAD, time và gaps-and-islands

**Trước bài:** S04; [P03](P03_windows_prefix.md) giúp liên hệ prefix/window.
**Tags:** `window-frame`, `running-total`, `moving-average`, `lag`, `lead`, `date`,
`retention`, `as-of`, `gaps-and-islands`, `first-row-per-group`.

## Partition, order và frame là ba quyết định khác nhau

Partition xác định population; order xác định sequence/peers; frame xác định
subset dùng cho frame-sensitive function ở current row.

```text
sales: (id1,day1,3), (id2,day1,3), (id3,day2,1)
current id2:
partition = tất cả ba events (nếu không PARTITION BY)
order(day,id) = id1,id2,id3
ROWS UNBOUNDED PRECEDING..CURRENT ROW = id1,id2
```

Với ORDER BY, default frame trong PostgreSQL/SQLite thông thường bao đến current
peer group, tương đương `RANGE UNBOUNDED PRECEDING..CURRENT ROW`. Không nhầm với
ROWS một dòng một lần. Không có ORDER BY thì default bao cả partition.

```sql
-- sql-check: s05-rows-range
WITH t(id,day,amount) AS (VALUES (1,1,3),(2,1,3),(3,2,1))
SELECT id,
 SUM(amount) OVER(ORDER BY day),
 SUM(amount) OVER(ORDER BY day,id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
FROM t ORDER BY id;
-- expected: [[1,6,3],[2,6,6],[3,7,7]]
```

`ROWS` đếm rows; `RANGE` dựa vào order values/peers và có restrictions khác nhau
khi dùng offset; `GROUPS` đếm peer groups ở engines hỗ trợ. Không tuyên bố ba
loại đều dùng được với cùng syntax trên mọi dialect.

## LAST_VALUE và frame endpoint

LAST_VALUE nhìn last row **trong frame**, không tự là last của partition. Muốn
partition end, chọn frame kết thúc `UNBOUNDED FOLLOWING` và order ổn định.

```sql
-- sql-check: s05-last-value
WITH t(id,v) AS (VALUES (1,3),(2,8),(3,5))
SELECT id, LAST_VALUE(v) OVER(ORDER BY id),
 LAST_VALUE(v) OVER(ORDER BY id ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
FROM t ORDER BY id;
-- expected: [[1,3,5],[2,8,5],[3,5,5]]
```

## LAG/LEAD không tự hiểu calendar

LAG lấy previous row theo window order, LEAD lấy next row. Trong PostgreSQL,
LAG/LEAD không bị giới hạn bởi frame như aggregate/LAST_VALUE; đừng suy rằng
ROWS CURRENT ROW sẽ làm LAG mất previous row.

```text
day         value  LAG(value)  có phải yesterday?
2026-01-01    4      NULL     chưa có previous
2026-01-03    7         4     Không: thiếu ngày02
```

So previous-day cần kiểm date difference=1 hoặc self join theo date-1. Monthly
retention cũng phải định nghĩa cohort, distinct customers, first-event rule,
next-day/next-period và denominator. Một user nhiều events không làm cohort lớn hơn.

```sql
-- sql-check: s05-lag-calendar
WITH t(day_no,v) AS (VALUES (1,4),(3,7),(4,8))
SELECT day_no,v,LAG(v) OVER(ORDER BY day_no),
 day_no-LAG(day_no) OVER(ORDER BY day_no),
 AVG(v) OVER(ORDER BY day_no ROWS BETWEEN 1 PRECEDING AND CURRENT ROW)
FROM t ORDER BY day_no;
-- expected: [[1,4,null,null,4.0],[3,7,4,2,5.5],[4,8,7,1,7.5]]
```

Ở day3, previous row là day1, gap2; moving2-row average5.5 không phải một phép
tự hiểu calendar. Ví dụ dùng integer units và averages có .5 để tránh lẫn với
exact decimal monetary arithmetic.

## Moving average và daily grain

`ROWS 6 PRECEDING` là7 rows, không luôn7 ngày. Muốn7 calendar days: aggregate
đúng một row/day, tạo calendar đầy đủ nếu contract cần zero days, rồi chọn frame.
Nếu chỉ có days01,03, rolling2 rows có hai days cách nhau2 ngày.

## Gaps-and-islands

Là grouping các sequences liên tục theo **định nghĩa continuity**. Với consecutive
integers đã dedup theo entity, `value - row_number` không đổi trong một island.

```sql
-- sql-check: s05-islands
WITH raw(v) AS (VALUES (1),(2),(2),(4),(5)),
distinct_values AS (SELECT DISTINCT v FROM raw),
numbered AS (SELECT v, v-ROW_NUMBER() OVER(ORDER BY v) AS island FROM distinct_values)
SELECT MIN(v),MAX(v),COUNT(*) FROM numbered GROUP BY island ORDER BY MIN(v);
-- expected: [[1,2,2],[4,5,2]]
```

Row-number trick đòi unit increments và duplicates đã xử lý. Consecutive IDs
không có nghĩa consecutive dates; LC601 và time-session exercise có contracts
khác. Session theo gap>threshold: LAG timestamp → flag new session, first row1
→ cumulative SUM(flag) theo entity/order. Timestamp ties cần explicit ordering.

## As-of snapshot

Filter effective_time≤cutoff **trước** khi rank descending theo entity; sau đó
pick row1 và áp missing/default policy. Rank cả tương lai rồi filter cutoff sẽ
mất historical state khi latest row nằm sau cutoff.

**Checkpoint:** với mọi window, ghi partition/order/frame/grain/ties/calendar
policy. Bài: LC197,180,1164,1204,626,1321,550,601.
Nguồn: [PostgreSQL window functions](https://www.postgresql.org/docs/16/functions-window.html),
[SQLite frames](https://www.sqlite.org/windowfunctions.html#frame_specifications).
