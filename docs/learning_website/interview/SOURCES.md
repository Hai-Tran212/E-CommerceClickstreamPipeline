# Nguồn, attribution và phạm vi xác minh

Ngày đọc metadata: **10/11/2026**. Nguồn bài là các trang problem chính thức của
LeetCode; từng record trong catalog có direct URL, title, frontend ID, difficulty
và `verified_on`. Learning tags, prerequisites và priority tiers do curriculum
này biên soạn, không được quảng bá là official LeetCode tags hoặc company tags.

- [LeetCode SQL 50](https://leetcode.com/studyplan/top-sql-50/).
- [LeetCode 75](https://leetcode.com/studyplan/leetcode-75/).
- [Python 3.11 documentation](https://docs.python.org/3.11/).
- [PostgreSQL 16 SQL documentation](https://www.postgresql.org/docs/16/sql.html).
- [SQLite window functions](https://www.sqlite.org/windowfunctions.html).

Catalog là tuyển chọn độc lập về SQL và Python patterns, tham khảo định hướng
của SQL50/LeetCode75. Chỉ metadata từng problem đã được xác minh; không xác minh
membership của từng bài trong official study plan hoặc nhận là bản sao nguyên vẹn.
Không lưu toàn bộ statement, editorial, user solutions hoặc hidden tests của
LeetCode. Đọc đề/constraints đầy đủ và submit trên trang gốc. Access hoặc dialect
có thể đổi; metadata snapshot không cam kết mọi bài đều free.

Các illustrations, tiny data, local challenge contracts và reference examples
trong folder này là nội dung tự viết để dạy concepts. Chúng không đại diện test
coverage của LeetCode hoặc evidence đã submit Accepted.

Ví dụ SQL được thực thi bằng `sqlite3` trên database in-memory, integer-unit
fixtures; đây không phải kiểm chứng mọi query trên PostgreSQL/MySQL/Spark hoặc
exact decimal behavior. Core window semantics được đối chiếu PostgreSQL16 và
SQLite docs, còn syntax engine-specific được gắn nhãn ở S06.

Direct bulk metadata endpoint bị HTTP403 trong môi trường chạy; metadata được
xác minh từ từng trang problem qua web reader. Ví dụ bài596 dùng URL hiện tại
`classes-with-at-least-5-students`, không giữ slug cũ dễ hiểu nhầm ngưỡng.
