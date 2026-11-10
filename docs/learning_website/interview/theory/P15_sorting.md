# P15 — Sorting, stability và divide-and-conquer

**Trước bài:** F02/F04, P02. **Tags:** `sorting`, `divide-and-conquer`, `bucket-sort`.
Sorting cần order/key rõ ràng. Stable sort giữ original order giữa những records
có equal keys; không có nghĩa toàn bộ row phải equal hoặc output không bao giờ đổi.

```text
records theo original order: (a,score2),(b,score1),(c,score2)
stable sort theo score:     (b,score1),(a,score2),(c,score2)
                                             a vẫn trước c
```

```python
# study-check: p15-sorting
rows = [("a", 2), ("b", 1), ("c", 2)]
ordered = sorted(rows, key=lambda row: row[1])
assert ordered == [("b", 1), ("a", 2), ("c", 2)]
assert rows[0] == ("a", 2)
values = [3, 1, 2]
assert values.sort() is None and values == [1, 2, 3]
```

`key` là function lấy sorting key; `lambda row: row[1]` trả phần tử thứ hai.
`sorted` tạo list mới, `.sort` thay list tại chỗ và trả None. Python bảo đảm
stability; không dùng `is` để kiểm equality của sorting keys.

```text
Merge sort:
             [4,1,3,2]
             /       \
          [4,1]      [3,2]
          /  \       /  \
        [4] [1]    [3] [2]
          \ /         \ /
          [1,4]      [2,3]
              \      /
             [1,2,3,4]
```

Merge hai sorted ranges: lấy head nhỏ hơn; invariant output là prefix đúng của
merged order. Khi equal, lấy bên trái trước để giữ stability. Mỗi level merge
tổng O(n) items, có O(log n) levels → O(n log n), buffer chuẩn O(n).

Quicksort partition: đặt values nhỏ/pivot/lớn vào vùng thích hợp, recurse các
phần chưa sorted. Balanced splits cho O(n log n); pivot tệ liên tiếp có recurrence
T(n)=T(n-1)+O(n) → O(n²). Randomized pivots cho expected bound, không worst-case
guarantee. Quickselect chỉ recurse phía chứa kth, expected O(n), vẫn có bad worst case.

```text
Three-way partition invariant (0/1/2):
[ 0s | 1s | unknown | 2s ]
  <low   <mid  mid..high  >high
Nếu swap2 ra đuôi: chưa tăng mid vì item mới swap vào chưa được kiểm.
```

Counting sort cần integer key range R bị chặn: O(n+R) time và O(R) counters.
Bucket theo frequency có thể hữu ích khi counts≤n; không mặc nhiên linear cho
arbitrary real values. Comparison sorting có lower bound Ω(n log n) cho arbitrary
distinct comparable keys; counting sort thoát mô hình đó bằng assumptions khác.

**Checkpoint:** chọn stable/in-place/order policy trước, rồi nêu assumptions của
bound. Bài: LC75,912; liên hệ LC347/215.
Nguồn API: [Python sorting HOWTO](https://docs.python.org/3.11/howto/sorting.html).
