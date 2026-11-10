# Local original challenges và test contracts

Catalog LeetCode dùng để dẫn bài gốc. Bộ local bên dưới là exercises tự biên soạn
cho website, không phải LeetCode statement/hidden tests hoặc bằng chứng Accepted.
Metadata external luôn ghi `execution=external_leetcode`, `local_judge_available=false`.

Mỗi local challenge có starter function/query, input contract, expected output,
public examples và submission cases gồm edge cases. Trong app học cá nhân,
“submission-only” là thời điểm hiển thị, không phải bảo mật testcase khỏi chủ máy.

## Python

| Local ID | Contract | Theory | Testcases phải phân biệt |
|---|---|---|---|
| PY01 | Đếm bits1 của nonnegative int; negative→ValueError | F00/P14 | 0, powers of2, nhiều bits1, input âm |
| PY02 | Dedup records `{id,price}` theo stable ID; equal retry giữ lần đầu; khác payload cùng ID→ValueError | P01/F03 | Empty, retry, same price khác IDs, conflict |
| PY03 | Đếm nonempty contiguous subarrays có tổng k; integers có thể âm | P03 | Zero, negatives, repeated prefixes; loại empty interval |
| PY04 | Top k largest values, giữ duplicates, output descending; k≤0→[] | P08 | k0, k>n, duplicates, negatives |
| PY05 | BFS distances trên directed adjacency list; missing neighbors là leaf | P12 | Cycles, unreachable nodes, branching, start isolated |
| PY06 | Tổng source decimal strings; nonfinite/negative→ValueError; trả decimal string exact | F01/Python Decimal | Empty, tiny decimal digits, trailing zeros, invalid/nonfinite |

PY06 chỉ có tối đa1.000 values, mỗi value fit7 integer/21 fractional positions;
reference dùng context precision50. Comparator yêu cầu string rồi so Decimal,
không ép float của learner sang string để làm test pass. Insignificant zeros
không ảnh hưởng equality. PY02 không trim IDs hoặc coi raw price strings khác
nhau là equal payload; immutable-source contract được giữ nguyên.

## SQL (SQLite, integer-unit fixtures)

| Local ID | Contract | Theory | Edge cases |
|---|---|---|---|
| SQL01 | Mỗi customer một row với event count và total; giữ zero-event customers | S02/S03 | Empty children, repeated sales, zero groups |
| SQL02 | Top2 **distinct** amounts mỗi team, giữ mọi tied rows | S04 | Ties, partition reset, team ít hơn2 ranks |
| SQL03 | Running total theo `(day_no,id)` với ROWS đến current row | S05 | Equal day, input out of order, negative correction |
| SQL04 | Consecutive day_no islands mỗi entity, dedup same-day deliveries | S05 | Duplicate days, gaps, multiple entities |
| SQL05 | Customers không có matching purchase, kể cả purchase có NULL customer | S03 | NOT IN NULL trap, empty right, repeated matches |

SQL fixtures khai báo schema và input rows cho từng case; tạo database in-memory
mới mỗi case. Monetary-like amount ở đây là **integer units**, không tuyên bố
SQLite REAL có exact precision như NUMERIC/Decimal.

## Cách chấm

- Python: deep equality theo contract; exception phải đúng type; không cho phép
  mutation làm ảnh hưởng testcase sau (fresh copied input mỗi case).
- SQL unordered output: so **bag/Counter tuples**, không dùng set xóa duplicates.
- SQL ordered output: so list rows theo specified order; window ORDER BY không
  thay final ORDER BY của SELECT.
- Không dùng “query chạy không lỗi” làm Accepted; phải so expected data.
- Có negative controls: default RANGE thay ROWS, ROW_NUMBER thay dense rank và
  NOT IN chứa NULL đều phải trượt case được thiết kế để phân biệt.

Các files `local_challenges.json`, `reference_python.py`, `reference_sql.json` và
`verify_curriculum.py` là bộ authoring/verification nhỏ cho nội dung này. Chúng
không phải API grader đã được tích hợp vào website, không chạy untrusted submissions
và không khởi động PostgreSQL/Spark hoặc pipeline Ecommerce.
