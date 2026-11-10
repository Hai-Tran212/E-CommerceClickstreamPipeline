# P04 — Binary search là tìm boundary trên predicate đơn điệu

**Trước bài:** F02, P02. **Tags:** `binary-search`, `monotone-predicate`.
Sorted array là một ứng dụng. Tổng quát: tìm vị trí đầu predicate từ False thành
True. Nếu predicate đổi qua lại, binary search không có chứng minh loại nửa vùng.

```text
a=[2,4,4,9], x=4, predicate a[i]>=4
index:       0 1 2 3 |4 sentinel
predicate:  F T T T |T
lo hi mid   action
0   4  2    True → hi=2
0   2  1    True → hi=1
0   1  0    False→ lo=1
lo=hi=1: first True / lower_bound
```

Invariant: indices<lo làFalse; indices≥hi trong valid array làTrue. Vùng chưa
biết[lo,hi). Mỗi bước shrink nên terminate. Sentinel n biểu diễn không tìm thấy.

```python
# study-check: p04-boundary
def lower_bound(a, x):
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] >= x:
            hi = mid
        else:
            lo = mid + 1
    return lo


assert lower_bound([2, 4, 4, 9], 4) == 1
assert lower_bound([2, 4], 8) == 2
assert lower_bound([], 4) == 0
```

Time O(log n), space O(1) với random access/predicate O(1). Nếu feasibility test
tốn O(n), search trên answer range R tốn O(n log R), không phải O(log n).
Koko-style: tăng speed không làm required time tăng; chứng minh monotonicity trước.

Rotated sorted array không có a[i]>=x đơn điệu toàn cục. Cần invariant khác, dựa
vào nửa nào sorted và constraints duplicates; đừng dùng lower_bound nguyên xi.
`bisect_left` tìm insertion point, không tự xác nhận equality hoặc original index.

Flatten matrix rồi binary search chỉ đúng khi **row-major sequence sorted**.
Rows riêng lẻ sorted chưa đủ: `[[1,9],[2,10]]` flatten thành `[1,9,2,10]`, predicate
không còn monotone. Constraint giữa cuối row trước và đầu row sau là điều cần kiểm.

**Bẫy:** `hi=mid` kết hợp inclusive interval không shrink ở mọi case.
**Checkpoint:** tự trace n=0,1, duplicate keys và target ngoài range.
Bài: LC704,35,74,153,33,875; [bisect docs](https://docs.python.org/3.11/library/bisect.html).
