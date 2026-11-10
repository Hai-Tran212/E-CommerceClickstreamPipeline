# Interview curriculum — hiểu trước, luyện sau

Phần mở rộng cho website học local: nền tảng máy tính, Python algorithms và SQL.
Không cần làm hết danh sách để bắt đầu interview. `core` là đường học chính;
`extension` mở rộng sau khi vững; `stretch` là bài khó tự chọn. Đây là coverage
các nhóm kiến thức phổ biến, không phải cam kết bao phủ mọi câu hỏi tuyển dụng.

## Đường đọc tổng quan

```text
F00 Bit / binary
   ↓
F01 Values / references / numeric representation
   ↓
F04 Python basics
   ↓
F02 Invariants / complexity / correctness
   ├── P01 → P02/P03 → P04/P05 → P06/P07/P08 → P09/P10/P11 → P12/P13/P14
   └── F03 Relational model → S01 → S02/S03 → S04 → S05 → S06/S07
```

Mũi tên là thứ tự đọc gợi ý, không phải mọi dependency bắt buộc giữa các nhóm.
Prerequisites chính xác từng card nằm ở `catalog.json.theory`; [roadmap](ROADMAP.md)
giải thích nhánh nào có thể học sớm và lộ trình theo mục tiêu. P15 là sorting
bổ sung sau P02; phần bits của P14 có thể đọc sớm sau F00/P01.

## Chọn bài theo tags

- [Python / algorithms](PYTHON_CATALOG.md): 86 bài, link LeetCode, độ khó và tags.
- [SQL](SQL_CATALOG.md): 59 bài từ SELECT đến ranking, frames, gaps-and-islands.
- [Tags và prerequisites](TAGS.md): taxonomy và bài theory dạy từng tag.
- [catalog.json](catalog.json): cùng dữ liệu ở dạng máy đọc, không cần database nội dung.
- [Quy cách challenge local](LOCAL_CHALLENGES.md): bài tự biên soạn, testcases và cách chấm.
- [Nguồn / kiểm chứng](SOURCES.md): nguồn chính thức và phạm vi đã xác minh.

Catalog là metadata và link ra LeetCode; không chứa bản sao toàn bộ đề, editorial
hoặc bộ hidden tests của LeetCode. Khi chọn Python, người học dùng ngôn ngữ Python
để giải bài thuật toán; đây không phải tag ngôn ngữ chính thức của LeetCode.
Access/SQL dialect xem trên trang gốc; không suy ra mọi bài đều miễn phí hoặc
chạy nguyên xi trên SQLite.

## Một bài theory phải đủ những gì?

1. Định nghĩa và điều kiện áp dụng; chỉ rõ input model và điều chưa giả định.
2. Illustration biểu diễn **trạng thái trước → thao tác → trạng thái sau**.
3. Một invariant hoặc lý do kết quả đúng, không chỉ mẹo nhớ code.
4. Một phản ví dụ cho cách hiểu sai dễ gặp.
5. Cú pháp nhỏ, expected output, edge cases và cost model phù hợp.
6. Checkpoint giải thích bằng lời trước khi mở challenge tương ứng.

ASCII traces và bảng nhỏ là illustration chính; Mermaid dùng cho dependencies.
Website có thể hiển thị từng dòng trace bằng nút Next sau này. Một hình trang trí
không thay thế trace và một code block chưa có expected output không đủ làm ví dụ.

Đọc [F00](theory/F00_binary.md) trước nếu chưa rõ bit/byte; đọc
[F03](theory/F03_relational_model.md) trước khi học JOIN hoặc window functions.
Chỉ phần tests/examples được checker chạy mới được ghi nhận là executed; các
link LeetCode chưa có nghĩa đã submit Accepted trên LeetCode.

## Chạy phần practice và kiểm chứng

Đọc [LOCAL_CHALLENGES.md](LOCAL_CHALLENGES.md), tự thử trước rồi mở
[reference Python](reference_python.py) hoặc [reference SQL](reference_sql.json).
Input/expected cases nằm ở [local_challenges.json](local_challenges.json).

Từ `ecommerce/`, chỉ cần Python standard library:

```powershell
uv run python docs/learning_website/interview/verify_curriculum.py
```

[Kết quả verification](VERIFICATION.md) phân biệt marked examples, author fixtures,
negative controls và metadata đã đọc trên LeetCode. Website/grader UI chưa được
triển khai trong bước biên soạn nội dung này.
