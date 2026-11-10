# Phạm vi và trải nghiệm học

## Theory

- Sidebar Phase → Lesson, mục lục trong bài và nút bài trước/bài sau.
- Hiển thị Markdown, code blocks, bảng, ví dụ và local links từ docs.
- Tìm bài theo tiêu đề; lưu bài đang đọc và trạng thái đã học.
- Mỗi lesson liên kết đến challenges dùng đúng kiến thức của bài đó.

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

## Năm challenges Python đầu tiên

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

## Thứ tự triển khai

1. Làm màn hình đọc docs và điều hướng phase 0–4.
2. Làm trọn một challenge với editor, Run, Submit và kết quả từng case.
3. Lưu progress, draft code và submissions bằng SQLite.
4. Thêm đủ năm challenges; kiểm tra code đúng, sai, exception và timeout.
5. Kiểm tra local links, refresh trang, reset bài và mở lại draft.

MVP hoàn tất khi có thể đọc một lesson, mở challenge, thử lời giải, thấy case
pass/fail và quay lại tiếp tục bài sau khi đóng/mở website.

## Sau MVP

SQL cơ bản có thể dùng SQLite và phải ghi rõ dialect. PostgreSQL/Spark labs dùng
runtime riêng tương ứng với lesson và fixture nhỏ. Spark chỉ khởi động khi người
học chọn lab Spark, không gắn vào thao tác mở bài đọc hoặc làm Python challenge.

Accounts nhiều người, leaderboard, AI tutor, cloud deployment, scheduler chạy
pipeline full dataset và CMS là những phần chưa nằm trong phạm vi đã thống nhất.
