# P03 — Sliding window và prefix sum

**Trước bài:** P01/P02. **Tags:** `sliding-window`, `prefix-sum`, `hash-map`, `counting`.
Window là đoạn contiguous, không phải subsequence. Dùng half-open interval[l,r):
length=r-l. Mỗi lần mở rộng/thu phải cập nhật đúng state của interval đó.

```text
a=[2,5,1,3], fixed k=2
window [0,2): 2+5=7
bỏ a[0], thêm a[2] → [1,3): 7-2+1=6
bỏ a[1], thêm a[3] → [2,4): 6-5+3=4
```

Variable window cần điều kiện validity mà việc di chuyển boundary có ý nghĩa.
Longest unique substring: giữ frequency/counts của window, shrink tới khi không
còn duplicate; mỗi index thêm/bỏ tối đa một lần → O(n) average hashing.

Minimum-cover window phải giữ required multiplicities. Nếu target là`aab`,
window`ab` có đủ set characters nhưng thiếu một`a`; set equality không đủ làm
validity predicate. Mỗi pattern cần predicate riêng trước khi viết vòng shrink.

```text
"abca": r thêm a cuối → [a,b,c,a] invalid
         bỏ a đầu    → [b,c,a] valid, length3
```

Không dùng máy móc sum-window cho arbitrary negatives. Với[1,-1,3], target≥3,
shrink-while-valid dừng sau khi bỏ1 (sum2), bỏ lỡ đoạn[3] length1. Positivity
chính là điều kiện làm phép shrink theo sum có tính đơn điệu trong bài thông dụng.

Prefix[k]=tổng a[0:k], prefix[0]=0. Vì hai prefixes chia sẻ phần đầu nên:

```text
a       = [3,1,4]
prefix  = [0,3,4,8]
sum a[1:3] = prefix[3]-prefix[1] = 8-3 = 5
```

Đếm subarray sum=k với negatives: nếu current prefix=s, cần số prefix cũ=s-k.
Query count **trước** khi thêm current prefix, để không đếm empty interval.

```python
# study-check: p03-prefix
def count_sums(values, k):
    frequencies, prefix, answer = {0: 1}, 0, 0
    for value in values:
        prefix += value
        answer += frequencies.get(prefix - k, 0)
        frequencies[prefix] = frequencies.get(prefix, 0) + 1
    return answer


assert count_sums([1, -1, 1], 1) == 3
assert count_sums([], 0) == 0
assert count_sums([0, 0], 0) == 3
```

Time/space average O(n). Prefix difference dùng được với tổng, không tự áp vào
min/max vì không có phép trừ để khôi phục range minimum.
**Checkpoint:** phân biệt window state với prefix history, và query-before-insert.
Bài: LC643,3,567,560,724; LC76 là stretch; [catalog](../PYTHON_CATALOG.md).
