# F01 — Giá trị, references, strings và số thập phân

**Prerequisite:** [F00](F00_binary.md). **Tags:** `references`, `mutability`, `string`, `decimal`.

Trong mô hình học Python, tên biến được bind tới object. Assignment một list
không tự copy list. Hình dưới là mô hình references, không phải sơ đồ địa chỉ RAM
hoặc layout nội bộ chính xác của CPython.

```text
a ─┐                    a ──→ outer A ──→ inner X [1]
   ├──→ list X [1,2]     b ──→ outer B ──┘
b ─┘                    b = a.copy(): outer mới, inner vẫn chung.
b.append(3) → cả a,b     deepcopy mới copy đệ quy các nested objects khi cần.
thấy X [1,2,3].
```

```python
# study-check: f01-alias
a = [[1]]
b = a.copy()
b[0].append(2)
assert a == [[1, 2]] and a is not b and a[0] is b[0]
x = [1, 2]
y = x
y.append(3)
assert x == [1, 2, 3]
```

`==` so equality theo type; `is` so cùng object. Dùng `x is None` để kiểm None,
không dùng `is` thay equality cho số/string. List mutable; string/tuple immutable
ở cấp container, nhưng tuple có thể chứa list mutable.

```text
"é" là một Unicode code point trong dạng composed.
UTF-8 encoding: hai bytes C3 A9.
len("é")=1; len("é".encode("utf-8"))=2.
Một ký tự nhìn thấy cũng có thể gồm nhiều code points (base + combining mark).
```

String index trong Python theo code points; không mặc nhiên theo bytes hoặc
graphemes. Với challenge chỉ có ASCII, ghi rõ constraint đó trước khi dùng array26.

Phân số thập phân1/10 không có biểu diễn hữu hạn trong binary giống1/3 không có
biểu diễn hữu hạn trong decimal. Float có precision hữu hạn nên phải làm tròn.

```python
# study-check: f01-numbers
from decimal import Decimal, localcontext

assert len("é") == 1 and len("é".encode("utf-8")) == 2
assert 0.1 + 0.2 != 0.3
with localcontext() as ctx:
    ctx.prec = 50
    assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
assert Decimal(0.1) != Decimal("0.1")
```

Decimal cũng có context precision; không phải phép tính nào cũng exact vô hạn.
Tạo từ string nguồn và chọn precision đủ cho scope. SQL NUMERIC/DECIMAL và
SQLite REAL có semantics khác nhau; [S06](S06_sets_strings_dialects.md) giải thích.

**Phản ví dụ:** shallow copy nested list không bảo vệ original input khỏi mutation.
**Checkpoint:** vẽ reference graph sau `a=[[]]; b=a*2`; hai inner lists có độc lập không?

Nguồn: [Python data model](https://docs.python.org/3.11/reference/datamodel.html),
[Decimal](https://docs.python.org/3.11/library/decimal.html).
