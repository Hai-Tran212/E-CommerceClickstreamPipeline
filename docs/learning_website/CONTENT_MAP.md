# Nguồn nội dung cho website

Các docs học gốc ở `ecommerce/docs/private/` đã được sao chép vào `content/`
trong folder này. Tài liệu kiến trúc, contracts và phase plans liên quan được gom
vào `references/`. Phần thiết kế website trước đây mới được trao đổi trong chat;
`README.md`, `SCOPE.md` và `DESIGN.md` ghi lại các quyết định đó thành tài liệu.

## Mở bộ docs đã gom

- [Trang đầu nội dung học](content/README.md).
- [Development guide](references/project/PROJECT_DEVELOPMENT_GUIDE.md).
- [Bản đồ phase/task](references/project/PHASE_TASK_STAGE_MAP.md).
- [Từ vựng project](references/project/VOCABULARY.md).
- [Source contract](references/ecommerce/source_contract.md).
- [Quality rules](references/ecommerce/dq_rules.md).
- [Gold model](references/ecommerce/gold_model.md).
- [Metric dictionary](references/ecommerce/metric_dictionary.md).
- [Real-sample validation](references/ecommerce/real_sample_validation.md).

Manifest trong `content/manifest.json` ghi source path tương đối với workspace,
copy path, SHA256 gốc và SHA256 sau khi điều chỉnh links. Bản sao không chứa
archives, PDF snapshots cũ, authoring scripts hoặc verification/cache outputs.
Các `practice_solutions.py` được giữ vì là lời giải tham chiếu dùng khi biên soạn
testcases; workbook dùng synthetic fixtures nhỏ được giữ kèm tài liệu.

## Danh mục học hiện có

Bảng dưới là snapshot Ecommerce ban đầu. Phần interview mới do mình biên soạn
được giữ riêng trong `interview/`, không chỉnh copies hoặc manifest của snapshot.

| Nhóm | Nội dung chính | Lessons / solutions |
|---|---|---:|
| Phase 0 | Python, source profiling, Decimal, identity, SQL | 5 / 5 |
| Phase 1 | Replay, SQL paging, Catalog HTTP, Bronze, recovery | 6 / 6 |
| Phase 2 | Spark, validation, identity, lookup joins, Silver Delta | 8 / 8 |
| Phase 3 | Star schema, Unknown, reconciliation, SQL metrics/ranking | 7 / 7 |
| Phase 4 | DAG, retry, parameters, runtime, observability, backfill | 6 / 6 |
| Tổng | Đường học từ source đến pipeline có evidence | **32 / 32** |

## Nhánh interview mới

| File / folder | Nội dung |
|---|---|
| [interview/README.md](interview/README.md) | Lối vào curriculum và quy cách theory |
| [ROADMAP.md](interview/ROADMAP.md) | Prerequisites và lộ trình core/extension/stretch |
| `interview/theory/` | 27 cards có illustrations; 5 foundation, 15 Python patterns, 7 SQL |
| [PYTHON_CATALOG.md](interview/PYTHON_CATALOG.md) | 86 bài LeetCode dùng để luyện bằng Python |
| [SQL_CATALOG.md](interview/SQL_CATALOG.md) | 59 bài LeetCode SQL |
| [TAGS.md](interview/TAGS.md), [catalog.json](interview/catalog.json) | 115 learning tags và metadata máy đọc |
| [LOCAL_CHALLENGES.md](interview/LOCAL_CHALLENGES.md) | 11 local exercises và comparison contracts |
| [local_challenges.json](interview/local_challenges.json) | 64 author-owned sample/submission cases |
| [verify_curriculum.py](interview/verify_curriculum.py) | Examples, local references, links và negative controls |
| [SOURCES.md](interview/SOURCES.md) | Attribution, nguồn chính thức và giới hạn xác minh |

Chỉ copy title/ID/difficulty/direct link từ LeetCode; learning tags tự biên soạn.
Không đưa statements/editorials/hidden tests LeetCode vào docs. Theory và local
fixtures tự viết được commit cùng website docs, khác private content snapshot.

## Mỗi loại docs xuất hiện ở đâu trên web?

| Nguồn | Vai trò |
|---|---|
| `content/phase*/README.md` | Trang đầu phase và thứ tự đọc |
| `content/phase*/lessons/*.md` | Theory chính, ví dụ, A/B/C |
| `content/phase*/solutions/*.md` | Phản hồi và lời giải theo từng lesson |
| `content/phase*/01_functions.md` | Tra function, input/output, caller và source thật |
| `content/phase*/02_*live_coding.md` | Theo luồng gọi hàm và luyện đọc/code |
| `content/phase*/03_evidence.md` | Kết quả thực nghiệm và giới hạn kết luận |
| `content/phase*/04_interview_workbook.md` | Nguồn để chọn coding challenges |
| `content/phase*/practice_solutions.py` | Reference khi biên soạn expected behavior/tests |
| `content/phase4/05_real_sample.md` | Bài đọc bổ sung về sample thật |
| `glossary.md`, `learning_method.md`, `interview_path.md` | Tra thuật ngữ, phương pháp học và ôn tập |

Phase 0 chưa có đầy đủ các nhóm reference như phase 1–4. Website phải điều hướng
theo files thực sự tồn tại, không giả định mọi phase có cùng bộ files.

## Quy ước nội dung

- Giữ nguyên phân biệt theory, practice, solution và source excerpt.
- Giữ contract về identity, exact Decimal, Unknown và source/version scope.
- Evidence fixture, real sample và full dataset phải có nhãn phạm vi riêng.
- Đánh dấu Python, SQLite, PostgreSQL hoặc Spark rõ ràng cho từng bài thực hành.
- Dùng fixtures nhỏ cho challenges, không nạp toàn bộ real dataset khi mở trang.
- Private learning content tiếp tục là dữ liệu local theo quy ước repo hiện có.

Các nguồn kiểm chứng curriculum hiện tại là `check_curriculum.py`,
`check_study_guides.py` và các reference examples trong `docs/private/`. Chúng
kiểm source excerpts, links và toy examples; không tự thay thế grader cho code
do người học submit qua website.

## Kiểm tra lần gom ngày 10/11/2026

- 134 files nguồn đã sao chép; 32 lessons và 32 paired solutions.
- Các fenced code examples trong Markdown giữ nguyên nội dung.
- Local Markdown links sau khi gom đã được kiểm tra tồn tại.
- Các link source/runtime ngoài bundle được ghi riêng trong manifest; chúng cần
  checkout Ecommerce tương ứng khi mở source hoặc chạy pipeline thật.
- Bốn legacy assessment fixtures không có trong nguồn được ghi nhận là unavailable,
  thay link hỏng bằng đường dẫn text. Không ảnh hưởng 32 lessons hiện hành.
- Một link `docs/source_contract.md` trong phase 6 được sửa tới bản contract đã gom.
