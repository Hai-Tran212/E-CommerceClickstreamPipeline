# F02 — Contract, invariant và complexity

**Prerequisite:** [F01](F01_values_memory.md). Một thuật toán đúng phải đúng với
mọi input thuộc contract, không chỉ input của ví dụ. Nêu rõ output order, mutation,
duplicate policy, input rỗng và trường hợp không tồn tại đáp án.

Invariant là điều giữ đúng ở một boundary của mỗi vòng lặp. Chứng minh ba bước:
đúng lúc đầu → một bước giữ đúng → khi dừng suy ra điều cần trả.

```text
Tính tổng [4,1,3], trước iteration i:
i   prefix đã xử lý   total
0   []                 0
1   [4]                4
2   [4,1]              5
3   [4,1,3]            8 → return
Invariant: total = tổng a[0:i]; không gồm a[i].
```

Big-O là cận trên tiệm cận theo input size và cost model, không phải số giây hoặc
bộ nhớ đo được. Dùng Θ khi khẳng định bậc tăng chặt. Có thể nói O(n) như upper
bound dù input may mắn kết thúc sớm; phải tách worst/average/amortized.

| Cách làm | Minh họa với n=8 | Worst-case theo mô hình cơ bản |
|---|---|---|
| Scan | 8 phần tử | O(n) |
| Halving search | 8→4→2→1 | O(log n) |
| Mọi cặp | 8×7/2=28 cặp | O(n²) |
| Sort so sánh | Chia và ghép các mức | O(n log n) với thuật toán có bound đó |

Hai vòng lặp liên tiếp không tự là O(n²); nested loop cũng cần tính số lần thực
chạy. Sliding window có hai pointers cùng chỉ tiến nên tổng bước O(n).

```python
# study-check: f02-count-work
def pair_count(n):
    return sum(1 for i in range(n) for j in range(i + 1, n))


assert pair_count(8) == 28
```

Python list index O(1), slice dài k tốn O(k) space/time; append amortized O(1),
pop(0) O(n). Dict/set lookup average O(1), không phải worst-case guarantee. String
join/copy phụ thuộc số characters. Big integer arithmetic phụ thuộc số bits.
Auxiliary space tách khỏi output space; recursion stack vẫn chiếm bộ nhớ.

**Phản ví dụ:** sort trước rồi scan là O(n log n), không thành O(n) vì scan nhanh.
**Checkpoint:** trước khi viết code, nói một invariant và một case làm lời giải
ngây thơ sai. Sau code, xác định n đo rows, characters, nodes hay edges.

Nguồn APIs: [collections.deque](https://docs.python.org/3.11/library/collections.html#collections.deque),
[bisect performance notes](https://docs.python.org/3.11/library/bisect.html#performance-notes).
