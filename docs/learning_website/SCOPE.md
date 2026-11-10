# Phạm vi và trải nghiệm học

## Theory

- Sidebar Phase → Lesson, mục lục trong bài và nút bài trước/bài sau.
- Hiển thị Markdown, code blocks, bảng, ví dụ và local links từ docs.
- Tìm bài theo tiêu đề; lưu bài đang đọc và trạng thái đã học.
- Mỗi lesson liên kết đến challenges dùng đúng kiến thức của bài đó.
- Theory interview đi theo dependency: bit/binary → values/references → Python
  basics → invariants/complexity; SQL bắt đầu từ relational model/grain/NULL.
- Mỗi card có state illustration, điều kiện áp dụng, phản ví dụ và checkpoint;
  dùng bảng/ASCII trace khi cần đọc offline, không chỉ đặt một function name.

Lessons là đường học chính. Function guides và source excerpts là tài liệu tra
cứu. Solutions được mở riêng sau khi người học thử hoặc xem hints.

## Coding Challenges

```text
┌──────────────────────────┬──────────────────────────┐
│ Đề bài                   │ Code editor              │
│ Yêu cầu, input/output    │ Starter function          │
│ Ví dụ, constraints       │                          │
│ Hints, bài theory liên quan│ [Reset] [Run] [Submit]  │
├──────────────────────────┴──────────────────────────┤
│ Testcases | Kết quả | Lịch sử submissions           │
│ Input → Expected → Actual; trạng thái và lỗi        │
└────────────────────────────────────────────────────┘
```

- **Run:** chạy các testcase mẫu, cho phép xem input/expected/actual.
- **Submit:** chạy cả testcase bổ sung và edge cases, lưu kết quả submission.
- **Reset:** khôi phục starter code của challenge.
- **Hints:** mở theo từng bước; solution là nội dung riêng với editor đang làm.
- **Feedback:** Accepted, Wrong Answer, Runtime Error hoặc Time Limit; hiển thị
  case bị lỗi và thông báo có ích cho việc sửa bài.
- Lưu code nháp để tiếp tục sau khi tải lại trang; dùng SQLite cho bản nháp và tiến độ.

Mỗi challenge có contract rõ: signature, input/output, thứ tự output có ý nghĩa
hay không, hành vi với input rỗng và exception nào được mong đợi.

## Gợi ý practice gắn với Ecommerce

| Challenge | Kiến thức | Cases cần có |
|---|---|---|
| Stable event identity | Source occurrence và row position | Cùng row retry; khác row nhưng cùng business values |
| Deduplicate immutable events | Dict, identity và conflict | Rỗng, identical retry, khác ID cùng payload, same-ID conflict |
| Exact Sales Value | Decimal, strings và total | Rỗng, nhiều số lẻ, precision; không đi qua float |
| Required input arrivals | Dict, missing và expected zero | Nguồn thiếu, nguồn zero hợp lệ, count mismatch |
| Scoped reconciliation | IDs, count và per-event value | Thiếu/extra/duplicate ID; cùng total nhưng sai payload |

Đây là danh sách khởi đầu được đề xuất từ nội dung hiện có. Khi viết từng bài,
chỉ dùng kỹ thuật đã được dạy trong lesson liên kết; không bắt người học tự đoán
API hoặc thuật toán mới.

## Interview curriculum đã bổ sung

- [Python catalog](interview/PYTHON_CATALOG.md): 86 links, từ arrays/hash đến
  binary search, windows, heap, tree/graph, greedy, backtracking, DP và bits.
- [SQL catalog](interview/SQL_CATALOG.md): 59 links, bao gồm joins/NULL, CTE,
  ROW_NUMBER/RANK/DENSE_RANK, LAG/LEAD, frames, running totals, moving averages,
  gaps-and-islands, retention, dates và string operations.
- [Tags](interview/TAGS.md): 115 learning tags, mapped tới 27 theory cards.
- [Local exercises](interview/LOCAL_CHALLENGES.md): 6 Python + 5 SQL exercises
  tự viết, có 64 testcase, reference và checker standard-library.

Đây là hai loại nội dung khác nhau: external LeetCode catalog và local original
judge assets. Website phải hiển thị rõ `Làm trên LeetCode` hay `Luyện local`,
không báo Accepted trên LeetCode khi mới pass local fixtures.

## Thứ tự triển khai

1. Làm màn hình đọc docs và điều hướng phase 0–4.
2. Làm trọn một Python và một SQL challenge với editor, Run/Submit và kết quả từng case.
3. Lưu progress, draft code và submissions bằng SQLite.
4. Tích hợp đủ 11 original exercises đã có; kiểm tra code/query đúng, sai, exception và timeout.
5. Kiểm tra local links, refresh trang, reset bài và mở lại draft.

MVP hoàn tất khi có thể đọc một lesson, mở challenge, thử lời giải, thấy case
pass/fail và quay lại tiếp tục bài sau khi đóng/mở website.

## Sau MVP

SQL local dùng SQLite và phải ghi rõ dialect; fixtures dùng integer units cho
amounts. PostgreSQL/Spark labs dùng
runtime riêng tương ứng với lesson và fixture nhỏ. Spark chỉ khởi động khi người
học chọn lab Spark, không gắn vào thao tác mở bài đọc hoặc làm Python challenge.

Accounts nhiều người, leaderboard, AI tutor, cloud deployment, scheduler chạy
pipeline full dataset và CMS là những phần chưa nằm trong phạm vi đã thống nhất.
