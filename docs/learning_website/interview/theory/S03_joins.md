# S03 — JOIN cardinality, anti join và NULL trap

**Trước bài:** S01/S02. **Tags:** `inner-join`, `left-join`, `self-join`, `cross-join`, `anti-join`, `not-exists`, `grain`.

JOIN tạo mỗi matching **pair**. Với key k có m left rows và n right rows, inner
join tạo m*n rows cho key đó; matching keys không tự là one-to-one.

```text
left:  a1(k), a2(k)     right: b1(k), b2(k), b3(k)
pairs: a1-b1 a1-b2 a1-b3 a2-b1 a2-b2 a2-b3 → 6 rows
```

```sql
-- sql-check: s03-fanout
WITH l(k) AS (VALUES ('k'),('k')),
     r(k) AS (VALUES ('k'),('k'),('k'))
SELECT COUNT(*) FROM l JOIN r ON l.k=r.k;
-- expected: [[6]]
```

LEFT JOIN giữ unmatched left rows bằng một NULL-extended result row. Filter child
ở ON nghĩa là chọn eligible matches; filter child ở WHERE có thể xóa unmatched
rows, biến hiệu ứng thành inner join đối với predicate đó.

```sql
-- sql-check: s03-left-join-count
WITH p(id) AS (VALUES (1),(2)),
     c(id,parent_id,state) AS (VALUES (10,1,'ok'),(11,1,'bad'))
SELECT p.id, COUNT(*), COUNT(c.id)
FROM p LEFT JOIN c ON c.parent_id=p.id AND c.state='ok'
GROUP BY p.id ORDER BY p.id;
-- expected: [[1,1,1],[2,1,0]]
```

Anti join chọn left rows **không có** eligible right match. NOT EXISTS thường
thể hiện trực tiếp contract; `LEFT JOIN ... WHERE child.key IS NULL` cần một
child key NOT NULL để phân biệt unmatched với matched nullable payload.

```sql
-- sql-check: s03-not-in-null
SELECT 2 NOT IN (1,NULL);
-- expected: [[null]]
```

`NOT IN` ở trên là UNKNOWN vì không chứng minh2 khác một unknown value. Với
NOT EXISTS, một right row có NULL key không tạo equality match cho non-NULL left
key; kết quả theo contract existence, không theo nullable list membership.

Self join vẫn là cùng quy tắc pair, chỉ dùng hai aliases của cùng relation.
Range join dùng điều kiện khoảng, ví dụ `sale.day BETWEEN price.start_day AND
price.end_day`. Nếu price intervals overlap thì một sale match nhiều prices;
range predicate không tự bảo đảm lookup unique. Phải kiểm grain và boundary
inclusive/exclusive trước weighted average hoặc as-of join.
Cross join tạo toàn bộ combinations, phù hợp dense grid như students×subjects;
sau đó left join events và count event key để giữ zero-count cells.

**Checkpoint:** trước join, đo key uniqueness ở cả hai phía và dự đoán row count.
Không dùng DISTINCT để che fanout làm sai value. Bài: LC175,577,1280,1581,183,
181,1731,1978; [table expressions](https://www.postgresql.org/docs/16/queries-table-expressions.html).
