# Interview curriculum verification

Kiểm chứng ngày **10/11/2026**, status **PASSED**.

| Phần | Kết quả |
|---|---:|
| Official LeetCode problem pages đã đọc metadata | 145 |
| Python / algorithms links | 86 |
| SQL links | 59 |
| Learning tags có theory mapping | 115 |
| Theory cards có text illustration và checkpoint | 27 |
| Marked Python examples đã chạy | 19 |
| SQL examples so exact expected rows | 11 |
| Original Python cases | 39 |
| Original SQLite cases | 25 |
| Negative controls bị loại đúng | 6 |

Checker chạy năm `unittest` groups với subcases; **64 fixture cases** là tổng39
Python +25 SQL, không nhầm thành64 independent unittest methods hoặc145 Accepted
LeetCode submissions. Prerequisite graph cũng được kiểm không có cycle.

Các negative controls bắt: COUNT(*) đếm NULL-extended row sau LEFT JOIN;
ROW_NUMBER bỏ tied ranks; default RANGE nhảy qua peers thay vì ROWS;
NOT IN có NULL làm mất unmatched customer; float mất decimal precision;
và so set làm mất duplicate multiplicity.

Đã chạy trên Python3.11 local với SQLite3.50.4 và image `ecommerce-phase2:local`
Python3.11 với SQLite3.40.1; cả hai PASS. Ruff check cho code/examples mới cũng PASS
(EXE002 bỏ qua vì Windows bind mounts đánh dấu files executable).

```powershell
uv run python docs/learning_website/interview/verify_curriculum.py
```

Report máy đọc được ghi ở ignored `data/probes/interview_curriculum.json`.
Checker không gọi network khi rerun; LeetCode page verification là metadata
snapshot ngày10/11, không phải availability monitoring hoặc kiểm hidden tests.
Không chạy Spark, PostgreSQL thật, Ecommerce pipeline hoặc learner submissions.

Website chưa được triển khai. Các assets này giúp xây grader sau đó; local
reference correctness trên fixtures không phải proof hoàn chỉnh của mọi lời giải
hoặc Big-O. Các concept/negative examples ngoài marked blocks được kiểm bằng
review lý luận và nguồn primary được link trong từng bài.
