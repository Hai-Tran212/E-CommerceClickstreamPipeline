# P08 — Heap, top-k và streaming

**Trước bài:** P01/P07. **Tags:** `heap`, `top-k`, `stream`, `quickselect`.
Min-heap đảm bảo parent≤children. Root nhỏ nhất; toàn bộ array **không sorted**.

```text
Heap array [2,5,3,9,7]        2
                           / \
                          5   3
                         / \
                        9   7
children của index i: 2i+1, 2i+2.
```

Giữ top k lớn nhất bằng min-heap size k. Invariant sau mỗi input prefix: heap
chứa k values lớn nhất của prefix (hoặc tất cả nếu chưa đủk). Root là cutoff.

```text
k=2, stream= [5,1,7,3]
đọc5 → [5]
đọc1 → [1,5]
đọc7 → thay1, heap [5,7]
đọc3 → bỏ3 vì3≤cutoff5
```

```python
# study-check: p08-topk
import heapq


def largest(values, k):
    if k <= 0:
        return []
    heap = []
    for value in values:
        heapq.heappush(heap, value)
        if len(heap) > k:
            heapq.heappop(heap)
    return sorted(heap, reverse=True)


assert largest([5, 1, 7, 3], 2) == [7, 5]
assert largest([], 2) == []
```

O(n log k) với k≥2; O(n) khi k=1; final presentation sort O(k log k), memory O(k).
Quickselect average O(n) nhưng worst-case O(n²) với lựa chọn pivot không có bound;
heap dễ giải thích hơn cho lần đầu. Heapify O(n), không phải n lần insert.

K-way merge heap giữ current head của mỗi sorted stream; pop nhỏ nhất rồi thêm
successor từ đúng stream đó. Median stream dùng lower max-heap/upper min-heap,
balance sizes lệch tối đa1 và mọi lower≤mọi upper. Heap entries bằng priority
nên có tie-breaker nếu payload không orderable.
**Checkpoint:** tại sao heap[1] không bảo đảm là second-smallest?
Bài: LC215,703,347,973; LC23/295 stretch. [heapq docs](https://docs.python.org/3.11/library/heapq.html).
