# F04 — Đọc được một function trước khi học pattern

**Trước bài:** F00/F01; có thể đọc song song phase0. Đây là cầu nối cú pháp cho
các marked examples trong foundations; không cần thuộc tất cả Python APIs.

```text
Input → parameter binding → statements theo thứ tự → return value
             │
        if chọn nhánh
        for/while lặp
        function call tạo call frame, rồi quay lại caller khi return
```

```python
# study-check: f04-control-flow
def positive_total(values):
    total = 0
    for value in values:
        if value > 0:
            total += value
    return total


assert positive_total([3, -2, 1]) == 4
assert positive_total([]) == 0
```

`def` khai báo function; indented body chỉ chạy khi call. `return` kết thúc call,
khác `print` ghi output. `assert condition` dùng kiểm một expectation, không phải
input validation cho app. Function không return rõ sẽ trả None.

List `[a,b]` có thứ tự/multiplicity; dict `{key:value}` ánh xạ keys; set `{a,b}`
membership không có index; tuple `(a,b)` immutable ở cấp container. `for x in xs`
đọc từng item; `enumerate(xs)` cho(index,item); `range(n)` tạo0..n-1.

```text
values=[3,-2,1]
value  condition  total trước → sau
 3     True          0 → 3
-2     False         3 → 3
 1     True          3 → 4
```

`=` bind/assign, `==` so equality. `and/or/not` kết hợp Python booleans; bitwise
`&/|/^` là phép khác. List/dict/set rỗng là falsy; không dùng `if x` thay kiểm
`x is None` nếu0/rỗng là input hợp lệ. Exceptions dừng normal flow cho tới handler;
trả0 để che một unexpected exception có thể làm verdict sai.

List comprehension `[x*2 for x in xs]` tạo list mới. Generator expression
`(x*2 for x in xs)` tạo values khi được consume; `sum(...)` mới consume ở ví dụ
total. `with` quản lý context; với Decimal nó tạm đặt precision rồi khôi phục.
`import` lấy module đã khai báo, không cho phép giả định external library có sẵn.

**Phản ví dụ:** default argument `items=[]` được tạo khi define function, có thể
bị share giữa calls. Dùng None rồi tạo list trong call nếu cần fresh mutable state.
**Checkpoint:** trace một call không chạy editor, nói output value khác stdout.
Tiếp [F02](F02_correctness_cost.md) rồi [P01](P01_arrays_hashing.md).
Nguồn: [Python tutorial](https://docs.python.org/3.11/tutorial/controlflow.html).
