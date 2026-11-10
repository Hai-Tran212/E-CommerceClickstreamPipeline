# S04 — CTE, subquery và ranking theo group

**Trước bài:** S02/S03. **Tags:** `cte`, `subquery`, `scalar-subquery`, `row-number`, `rank`, `dense-rank`, `top-n-per-group`, `window-function`, `relational-division`.

CTE (`WITH name AS (...)`) đặt tên một intermediate relation. Nó giúp chia bước
và chỉ rõ grain, không bảo đảm materialize hoặc tăng tốc. Correlated subquery
tham chiếu row outer; planner có thể rewrite, nên không đoán runtime từ syntax.

Window function giữ rows ở grain hiện tại, khác GROUP BY gộp rows. `PARTITION BY`
chia independent populations; `ORDER BY` trong OVER định nghĩa thứ tự/ranking.

```text
team A: amounts90,90,70        team B: amount5
amount  ROW_NUMBER  RANK  DENSE_RANK
90           1       1       1
90           2       1       1
70           3       3       2
B:5          1       1       1  # reset partition
```

```sql
-- sql-check: s04-ranking
WITH t(id,team,amount) AS (VALUES (1,'A',90),(2,'A',90),(3,'A',70),(4,'B',5))
SELECT id,
 ROW_NUMBER() OVER(PARTITION BY team ORDER BY amount DESC,id),
 RANK() OVER(PARTITION BY team ORDER BY amount DESC),
 DENSE_RANK() OVER(PARTITION BY team ORDER BY amount DESC)
FROM t ORDER BY team,amount DESC,id;
-- expected: [[1,1,1,1],[2,2,1,1],[3,3,3,2],[4,1,1,1]]
```

Exact top2 rows dùng row_number≤2 với deterministic tie-breaker. Top2 distinct
amount ranks dùng dense_rank≤2 có thể trả3 rows ở teamA. Thêm id vào ORDER BY
của DENSE_RANK sẽ phá peer ties vì ranking tuple(amount,id) trở nên unique.

```text
Raw sales a:6, a:6, b:10
Rank raw rows → b10 đứng trước mỗi a6: sai câu hỏi top article theo tổng.
Aggregate article → a12,b10 → rank aggregate → a trước b.
```

Lọc window result ở outer query/CTE; không đặt `ROW_NUMBER()...` trong WHERE của
cùng query block. Scalar-subquery contract cần phân biệt “một row có NULL” với
“zero result rows” khi không có nth distinct value; các judge có thể yêu cầu khác.

Relational division: “mua mọi product” là so set coverage, không phải raw event
count. DISTINCT product IDs của customer so với required product population;
nếu danh sách required có ràng buộc/filter, numerator phải cùng scope. Empty
required population cần policy: universal condition có thể vacuously true.

**Checkpoint:** chọn grain, peer keys, tie-breaker và missing-rank output shape.
Bài: LC178,184,185,176,177,1045,1174,585.
Nguồn: [window tutorial](https://www.postgresql.org/docs/16/tutorial-window.html),
[WITH queries](https://www.postgresql.org/docs/16/queries-with.html).
