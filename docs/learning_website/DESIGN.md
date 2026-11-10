# Thiết kế kỹ thuật cơ bản

## Một ứng dụng Python local

```text
Browser: HTML / CSS / JavaScript
                 │
                 ▼
             FastAPI
           /    |     \
    Markdown  SQLite  Python test runner
```

FastAPI phục vụ giao diện và API trong một ứng dụng. Frontend dùng JavaScript
thuần để lấy nội dung, gửi code và hiển thị kết quả. Cách này dùng lại Python đã
quen trong project; không cần thêm frontend framework hay database server.

## Nội dung và trạng thái

- **Theory:** Markdown hiện có, kèm một danh mục nhỏ xác định phase, thứ tự bài,
  tiêu đề và bài thực hành liên quan. Không tạo một bản theory trong database.
- **Challenge:** đề Markdown, starter code và testcase files. Bài tập không được
  tự động sinh ra từ mọi code block: cần chọn input nhỏ, contract và expected
  results được review trước.
- **Interview:** `interview/catalog.json` là external link metadata để filter theo
  track, tags, difficulty và tier; `local_challenges.json` chỉ chứa original exercises.
  Field `execution`/`origin` giúp UI không gộp external catalog thành local judge.
- **SQLite:** chỉ lưu trạng thái người học: lesson progress, draft code và submissions.
  File database là local output được Git bỏ qua.

Các lessons có A/B/C và solutions là nguồn để biên soạn challenge. Một bài A yêu
cầu dự đoán hoặc bài C yêu cầu giải thích không nhất thiết trở thành coding task.
Source excerpts có imports/caller context, không phải các snippets chạy độc lập.

## Chấm Python challenge

1. Người học gửi challenge ID, code và thao tác Run/Submit.
2. Backend lấy starter contract và tests theo challenge ID đã khai báo.
3. Ghi code vào thư mục tạm và gọi Python runner bằng process riêng.
4. Runner chạy tests và trả kết quả có cấu trúc: status, passed/total, thông báo
   lỗi và expected/actual của cases được phép hiển thị.
5. Backend lưu submission khi Submit; frontend hiển thị feedback và giữ draft.

Dùng `unittest` cho assertions và `subprocess` để đặt timeout, lấy stdout/stderr.
Giới hạn độ dài code và lượng output, chạy từng submission cho MVP. Tránh chạy
code người học bằng `exec` ngay trong process FastAPI hoặc import pipeline có
side effects chỉ để chấm một function nhỏ.

Process riêng và timeout là quản lý thực thi, không phải sandbox bảo mật. Phạm vi
là code do chính người dùng viết trên localhost. Nếu mở cho người khác hoặc đưa
lên mạng, execution isolation phải được thiết kế và kiểm chứng riêng.

## API theo nhu cầu màn hình

| Nhóm | Dữ liệu cần trao đổi |
|---|---|
| Lessons | Danh sách theo phase, nội dung Markdown, challenge liên quan |
| Challenges | Đề, starter code, signature, examples và hints |
| Run / Submit | Challenge ID + code → trạng thái và kết quả từng test |
| Progress / Draft | Bài đang học, completed flag, code đang viết |
| Submissions | Lịch sử kết quả của một challenge |

Tên routes và schema cụ thể sẽ được viết khi triển khai; tài liệu này chưa phải
API đã tồn tại. App chỉ đọc các docs được khai báo trong content map, không phục
vụ toàn bộ filesystem hoặc biến một path tùy ý thành endpoint đọc file.

## SQL và Spark

MVP có Python thuần và SQL cơ bản với database SQLite in-memory mới cho mỗi case.
Reference/fixtures đã được kiểm riêng trong `interview/`; bước triển khai website
mới nối chúng vào Run/Submit, timeout và draft UI. SQL ordered results so list;
unordered results so bag/Counter, giữ duplicate multiplicity. Bài PostgreSQL hoặc Spark không được chấm như thể
SQLite có cùng dialect, Decimal behavior hoặc execution model.

Core window lessons có tests cho ties, default RANGE, explicit ROWS và LAST_VALUE.
Không auto-port các bài LeetCode dùng MySQL functions/regex sang SQLite. SQL
reference runner hiện tại chỉ chạy queries do author review, không phải endpoint
thực thi query từ browser đã được triển khai.

Khi thêm Spark lab, tái sử dụng môi trường Spark/Delta đã có, chạy từng lab trên
fixture nhỏ và ghi rõ runtime. Không khởi động lại full Ecommerce pipeline sau
mỗi lần bấm Run. Máy 16 GB vẫn dành được tài nguyên cho việc đọc và luyện Python.

## Tài liệu API tham khảo

- [FastAPI: Static Files](https://fastapi.tiangolo.com/tutorial/static-files/).
- [Python: sqlite3](https://docs.python.org/3.11/library/sqlite3.html).
- [Python: unittest](https://docs.python.org/3.11/library/unittest.html).
- [Python: subprocess](https://docs.python.org/3.11/library/subprocess.html).
