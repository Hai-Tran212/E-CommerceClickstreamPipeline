# S07 — Index, query plan và writes có scope

**Trước bài:** F03/S03/S04. **Tags:** `indexes`, `query-plan`, `transactions`, `deduplication`, `delete`.

Index là access structure; constraint là điều kiện dữ liệu phải thỏa. Một unique
index có thể thực thi uniqueness, nhưng không phải mọi index đều unique.

```text
Composite index (team, score): conceptual sorted keys
(A,10) (A,20) (A,30) (B,5) (B,8)
team='A', score>=20 → một vùng liên tục có thể được tìm.
score>=20 không filter team → nhiều vùng; không suy ra cùng hiệu quả truy cập.
```

Đây là hình logical keys, không phải B-tree pages layout. Planner chọn scan/index
dựa rows, selectivity, statistics và costs; table nhỏ có thể scan rẻ hơn index.
EXPLAIN cho estimated plan, EXPLAIN ANALYZE thực thi query và đo execution.
Với DML, không chạy ANALYZE như một read-only inspection trên dữ liệu thật.

Một index không tự đảm bảo ORDER BY của result khi query không yêu cầu. JOIN
algorithm có thể nested-loop/hash/merge tùy engine/plan; không gắn Big-O một
JOIN chỉ từ từ khóa SQL.

Dedup write phải có winner contract. Ví dụ một exercise cho phép giữ smallest
id mỗi email; đó là quy định của exercise, **không** thay immutable-conflict policy
của Ecommerce. Preview selected loser IDs trước DELETE, dùng transaction và fixture DB.

```text
email e: ids2,5,8; policy keep min(id)
rank by id → keep2, losers5/8
Nếu hai records cùng ID mà payload khác: không gọi đó là harmless retry.
```

Transaction atomicity: hoặc toàn bộ statements được commit, hoặc rollback các
thay đổi trong transaction. Atomic không đồng nghĩa serializable, và một local
SQLite test không chứng minh multiwriter behavior của PostgreSQL.

```text
Transfer30: A100,B0 → UPDATE A70 → UPDATE B30 → COMMIT
Nếu lỗi trước commit và rollback: A100,B0.
Hai statements tự commit riêng có thể để state A70,B0 sau lỗi.
```

Python `sqlite3` defaults/autocommit có khác giữa versions; test mở transaction
rõ ràng, không suy diễn chỉ vì đang dùng `with` thì mọi engine giống nhau.
**Checkpoint:** nói predicate scope, key, expected rows affected, rollback và
plan evidence. Bài write: LC196; các tag index/transactions là theory extensions,
không giả vờ một LeetCode SELECT đã kiểm tra production database operations.
Nguồn: [PostgreSQL indexes](https://www.postgresql.org/docs/16/indexes.html),
[EXPLAIN](https://www.postgresql.org/docs/16/using-explain.html),
[transactions](https://www.postgresql.org/docs/16/tutorial-transactions.html).
