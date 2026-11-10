# S02 — Aggregation, HAVING và denominator

**Trước bài:** F03/S01. **Tags:** `group-by`, `having`, `count`, `count-distinct`, `avg`, `conditional-aggregation`, `division`, `weighted-average`.

GROUP BY đổi grain từ input row sang một row/group. WHERE loại input rows;
HAVING lọc groups sau aggregate. Chọn column ngoài group/aggregate có thể bị
engine từ chối hoặc tạo kết quả không portable; không dựa SQLite bare-column behavior.

```text
input team,score: (A,4), (A,NULL), (B,6)
groupA → COUNT(*)2, COUNT(score)1, SUM4, AVG4
groupB → COUNT(*)1, COUNT(score)1, SUM6, AVG6
AVG ignores NULL, không tự coi NULL là0.
```

```sql
-- sql-check: s02-aggregation
WITH t(team,score) AS (VALUES ('A',4),('A',NULL),('B',6))
SELECT team, COUNT(*), COUNT(score), SUM(score), AVG(score)
FROM t GROUP BY team ORDER BY team;
-- expected: [["A",2,1,4,4.0],["B",1,1,6,6.0]]
```

Conditional counts: `SUM(CASE WHEN condition THEN 1 ELSE 0 END)`. COUNT của CASE
khác vì COUNT chỉ đếm non-NULL: `COUNT(CASE WHEN ... THEN 1 ELSE 0 END)` đếm cả
zero rows, sai nếu muốn đếm condition TRUE.

```text
status: success, failure, failure
SUM(CASE ...1 ELSE0)=1
COUNT(CASE ...1 END)=1
COUNT(CASE ...1 ELSE0 END)=3  # bẫy
```

Một rate phải định nghĩa numerator và denominator trên cùng population: sales
quarantine dùng events, không dùng exploded reasons; confirmation rate cần nói
user không có attempts trả0 hay NULL. `NULLIF(denominator,0)` tránh chia0 nhưng
không tự chọn business policy.

```text
Group1: tổng10 trên1 row → avg10
Group2: tổng0 trên9 rows → avg0
AVG(10,0)=5 sai overall average.
Weighted average = (10+0)/(1+9)=1.
```

SQLite integer division `5/2` trả2, nên chọn numeric expression phù hợp. Dùng
1.0 giúp demo tỷ lệ trên integers nhưng không thay exact Decimal/NUMERIC cho
monetary contract. ROUND chỉ áp ở bước output khi đề yêu cầu.

**Cost:** group có thể hash hoặc sort; query text không đủ để khẳng định O(n).
**Checkpoint:** viết grain và denominator trước SQL. Bài: LC596,1934,1251,1211,
1193,1084,182,262; [aggregate docs](https://www.postgresql.org/docs/16/functions-aggregate.html).
