# Website học local — Theory và Coding Challenges

Thư mục này gom các quyết định và tài liệu dành riêng cho website học tập đã
thảo luận. Website dùng nội dung từ project Ecommerce: theory theo cách đọc của
W3Schools, coding challenges có testcases theo cách luyện của LeetCode.

**Trạng thái:** tài liệu thiết kế; chưa triển khai website hoặc code runner.

## Đọc theo thứ tự

1. [Phạm vi và trải nghiệm học](SCOPE.md): màn hình, tính năng và MVP.
2. [Thiết kế kỹ thuật cơ bản](DESIGN.md): ít tech stack, nội dung và cách chấm bài.
3. [Nguồn nội dung học](CONTENT_MAP.md): docs nào được sử dụng và vai trò của chúng.
4. [Interview curriculum](interview/README.md): theory có illustrations, tags,
   LeetCode Python/SQL và bài local có testcases.

## Nội dung học đã gom vào cùng folder

```text
learning_website/
  README.md
  SCOPE.md
  DESIGN.md
  CONTENT_MAP.md
  interview/
    README.md / ROADMAP.md / TAGS.md
    theory/                   # Bit/binary → algorithms và SQL windows
    PYTHON_CATALOG.md / SQL_CATALOG.md / catalog.json
    LOCAL_CHALLENGES.md / local_challenges.json
    reference_python.py / reference_sql.json / verify_curriculum.py
  content/
    README.md
    glossary.md
    learning_method.md
    interview_path.md
    RUN_EXAMPLES.md
    phase0/ ... phase4/
      README.md
      lessons/
      solutions/
      ... function guides, workbooks, reference exercises
    manifest.json
  references/
    ecommerce/     # Architecture, contracts, dictionaries, gate evidence docs
    project/       # Development guide, phase plans và workbook fixtures nhỏ
```

Bắt đầu học ở [content/README.md](content/README.md). Các phase:
[0](content/phase0/README.md), [1](content/phase1/README.md),
[2](content/phase2/README.md), [3](content/phase3/README.md),
[4](content/phase4/README.md).

Đã gom **134 files nội dung/tham chiếu**: 95 files trong `content/` và 39 files
trong `references/`, gồm **32 lessons, 32 solutions** và 4 bộ reference Python
exercises. Manifest là file kiểm kê bổ sung, không tính trong 134 files nguồn.
Những số này chỉ mô tả snapshot Ecommerce ban đầu, không gồm nhánh interview mới.

Nhánh interview có **27 theory cards, 115 learning tags, 86 bài Python/algorithms
và 59 bài SQL trên LeetCode**. Từng bài có link gốc, difficulty đã kiểm tra và
theory prerequisite. **11 local original exercises với 64 cases** có thể dùng
khi xây grader; các bài LeetCode vẫn làm/submit ở trang gốc.

Nội dung là bản sao chụp của docs học hiện tại, có sửa relative links cho vị trí
mới. Docs gốc vẫn nằm tại vị trí cũ để các checker/generator của Ecommerce tiếp
tục hoạt động. Sửa docs gốc sau này không tự cập nhật bản sao; đối chiếu
`content/manifest.json` khi refresh để tránh ghi đè nội dung đã biên tập cho web.

Các link tài liệu bên trong bundle trỏ tới bản đã gom. Link source code hoặc
evidence runtime chưa sao chép vẫn trỏ về checkout Ecommerce; function excerpts
trong bài được giữ nguyên. Lệnh CLI trong bài tiếp tục chạy từ `ecommerce/` như
nguồn gốc, không phải từ folder website.

`content/` và `references/` là tài liệu học local, được Git bỏ qua giống các docs
private gốc. Tài liệu thiết kế và nhánh `interview/` mới biên soạn được commit. Bundle không
chứa real dataset, `.env`, private credentials, Delta output hoặc caches.

Một assessment phase 0 cũ tham chiếu bốn CSV fixture chưa có trong checkout.
Bản sao ghi rõ điều này và giữ các đường dẫn đó ở dạng text, không tạo fixture
giả. Các lessons/solutions hiện tại vẫn đầy đủ. Một link sai trong phase 6 đã
được chỉnh tới source contract thực tế; chi tiết nằm trong manifest.

## Các quyết định đã thống nhất

| Phần | Lựa chọn |
|---|---|
| Môi trường | Local, một người học, chạy trên máy cá nhân |
| Giao diện | HTML/CSS/JavaScript thuần |
| Backend | Python + FastAPI, phục vụ cả giao diện và API |
| Dữ liệu người học | SQLite qua `sqlite3`: tiến độ, code nháp và submissions |
| Theory | Markdown của docs hiện có, điều hướng theo Phase → Lesson |
| Thực hành | Python và SQL cơ bản; starter code, testcases, Run/Submit và feedback |
| SQL local | SQLite, integer-unit fixtures và dialect được khai báo rõ |
| Spark | Lab nhỏ bổ sung sau; dùng runtime Spark thực tế |

Vòng học chính: **Đọc → Dự đoán → Tự code → Chạy testcase → Sửa → Giải thích**.

MVP đọc được phase 0–4 và nhánh theory interview. Khi triển khai grader, làm trọn
một Python và một SQL exercise trước, rồi tích hợp bộ 11 local exercises đã có.
Ưu tiên thao tác dễ hiểu, nội dung đúng và feedback hữu ích. Đây là một website
học cá nhân với phạm vi cơ bản, phù hợp trình độ intern.

Kiểm chứng nội dung interview bằng Python standard library, từ `ecommerce/`:

```powershell
uv run python docs/learning_website/interview/verify_curriculum.py
```

Lệnh này kiểm reviewed examples/test fixtures và links; không phải website hoặc
API chấm untrusted submissions. [Kết quả kiểm chứng](interview/VERIFICATION.md).
