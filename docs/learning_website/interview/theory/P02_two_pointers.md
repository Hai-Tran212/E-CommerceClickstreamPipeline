# P02 — Two pointers và điều kiện loại candidate

**Trước bài:** [P01](P01_arrays_hashing.md). **Tags:** `two-pointers`, `sorting`, `greedy`.
Hai pointers là cách giữ boundary của vùng cần xét. Tính đúng đến từ chứng minh
những candidates bị bỏ không chứa đáp án cần tìm, không đến từ việc dùng hai biến.

```text
Sorted a=[1,3,4,7], target8
l r  tổng  lý do di chuyển
0 3   8    tìm được1+7

target9:
0 3   8<9  a[l]+a[j]≤8 với mọi j≤r → bỏ l
1 3  10>9  a[i]+a[r]≥10 với mọi i≥l → bỏ r
1 2   7<9  bỏ l → l=r, không có pair hai vị trí
```

```python
# study-check: p02-two-pointers
def sorted_pair(a, target):
    left, right = 0, len(a) - 1
    while left < right:
        value = a[left] + a[right]
        if value == target:
            return (left, right)
        if value < target:
            left += 1
        else:
            right -= 1
    return None


assert sorted_pair([1, 3, 4, 7], 8) == (0, 3)
assert sorted_pair([1, 3, 4, 7], 9) is None
```

Time O(n), space O(1) cho **đã sorted input**. Sort thêm tốn O(n log n), và có
thể làm mất original indices nếu không mang indices theo.

Palindrome dùng opposing pointers so hai đầu rồi thu vùng chưa kiểm. Fast/slow
pointer ở linked list có invariant khác; đọc P06. Three-sum: sort, cố định một
value rồi two-sum phần đuôi, O(n²); skip equal values theo contract unique triples.

Container area=min(height[left],height[right])*(right-left). Giữ nguyên đầu thấp
và giảm width không thể tăng area; vì vậy bỏ đầu thấp là an toàn khi tìm maximum.
Đây là một proof riêng, không phải phép move theo tổng của sorted two-sum.

**Bẫy:** input không sorted không cho phép suy luận tổng quá nhỏ thì tăng left.
**Checkpoint:** nói rõ mỗi lần move bỏ những cặp nào và tại sao an toàn.
Bài: LC125,167,15,11; [catalog](../PYTHON_CATALOG.md).
