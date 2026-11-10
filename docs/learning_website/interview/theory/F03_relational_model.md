# F03 — Row grain, bag, keys và NULL

**Prerequisite:** [F02](F02_correctness_cost.md). **Tags:** `grain`, `keys`, `duplicates`, `null`.

Một row nghĩa gì phải được nêu trước khi JOIN hoặc COUNT. SQL SELECT mặc định
giữ duplicates: hành vi bag/multiset, không phải set toán học. Thứ tự rows không
được bảo đảm khi không có ORDER BY.

```text
sales grain: một source occurrence
id  customer  amount
a   c1        7
b   c1        7

SELECT customer,amount → (c1,7), (c1,7)  # hai rows
SELECT DISTINCT ...   → (c1,7)          # một tuple giá trị
Business values bằng nhau ≠ cùng occurrence identity.
```

Candidate key là tập attributes xác định duy nhất một row theo contract. Primary
key là key được chọn và có uniqueness/NOT NULL; composite key có nhiều columns.
UNIQUE constraint xử lý NULL theo engine/options, không được suy ra y hệt primary key.
Foreign key ràng buộc một
reference tới key bên parent, không tự chứng minh mọi JOIN là one-to-one.
Quan hệ one-to-many làm số rows tăng hợp lệ khi grain đổi.

NULL biểu diễn thiếu/unknown, không bằng chuỗi rỗng hay số0. So sánh thông thường
với NULL tạo UNKNOWN; WHERE chỉ giữ TRUE. `IS NULL` là phép kiểm riêng.

| Điều kiện | TRUE | FALSE | UNKNOWN |
|---|---|---|---|
| WHERE giữ? | Có | Không | Không |
| NOT kết quả | FALSE | TRUE | UNKNOWN |

```text
id  score
1   5
2   NULL
COUNT(*)=2; COUNT(score)=1; SUM(score)=5.
Empty input: COUNT(*)=0; SUM(score)=NULL (trước COALESCE).
```

SQL logical evaluation hữu ích để suy luận, không phải physical execution plan:

```text
FROM/JOIN → WHERE → GROUP BY → HAVING → window calculations
          → SELECT result / DISTINCT → ORDER BY → LIMIT
```

Window functions nhìn population sau WHERE/GROUP/HAVING; muốn lọc kết quả window
trong PostgreSQL/SQLite, dùng outer query/CTE. Không gọi ORDER BY của window là
thứ tự presentation của cả result.

**Phản ví dụ:** `COUNT(customer_id)` sau LEFT JOIN vẫn đếm parent ID ở row không
có child; muốn đếm child dùng child key NOT NULL. **Checkpoint:** với mỗi query,
ghi grain trước/sau, key, duplicate policy, NULL policy và output order.

Nguồn: [PostgreSQL table expressions](https://www.postgresql.org/docs/16/queries-table-expressions.html),
[aggregate functions](https://www.postgresql.org/docs/16/functions-aggregate.html).
