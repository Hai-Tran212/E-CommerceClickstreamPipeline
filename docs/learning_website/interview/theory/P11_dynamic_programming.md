# P11 — DP: state trước, recurrence sau

**Trước bài:** P10/F02. **Tags:** `dp`, `memoization`, `knapsack`, `unbounded-knapsack`, `kadane`.
DP tái sử dụng lời giải subproblems khi state đã tóm tắt đủ quá khứ. Memoization
lưu kết quả recursive states; tabulation tính states theo dependency order.

```text
Stairs, bước1 hoặc2, ways[n]=ways[n-1]+ways[n-2]
Dependency:  ways0=1 → ways1=1 → ways2=2 → ways3=3 → ways4=5
ways0=1: một cách hoàn tất khi không còn bước, không phải một lần leo vật lý.
```

```python
# study-check: p11-dp
def stairs(n):
    if n < 0:
        raise ValueError("n must be nonnegative")
    previous, current = 1, 1
    for step in range(2, n + 1):
        previous, current = current, previous + current
    return 1 if n == 0 else current
assert [stairs(n) for n in range(5)] == [1, 1, 2, 3, 5]
```

O(n) arithmetic operations, O(1) stored integers; integer bit lengths vẫn tăng
theo n. Không gọi memory O(1) bits nếu tính arbitrary-precision integers.

| Pattern | State / transition | Order / base |
|---|---|---|
| House Robber | best[i]=max(best[i-1], best[i-2]+value[i]) | Prefix tăng; cho phép chọn rỗng nếu contract cho phép |
| Coin Change minimum | dp[a]=min(dp[a-c]+1) với c≤a | dp0=0; unreachable=∞; coins>0 |
| 0/1 subset sum | reachable sau mỗi item | Một array update amount giảm để không reuse cùng item |
| Unbounded coins | Item được reuse | Amount tăng có thể dùng state vừa cập nhật; phân biệt combinations/permutations |
| LCS | dp[i][j]=LCS hai prefixes | Equal→diagonal+1; khác→max(trên,trái); empty prefix0 |
| Kadane | end[i]=max(a[i],end[i-1]+a[i]) | Nonempty answer: init bằng a0, không bằng0 |

```text
Kadane [-4,-2,-5]: end=-4 → -2 → -5; best=-2.
Init best=0 sẽ trả empty sum0, sai contract nonempty.

0/1 sum: có một coin2. Update ascending làm reachable2→reachable4 cùng lượt,
vô tình biến thành unbounded. Update descending giữ invariant dùng item tối đa1.
```

**Checkpoint:** nói state, transition, base, dependency order và số states trước
khi code. Recursion không tự là DP nếu chưa có reuse. Bài: LC70,198,322,62;
LC300,1143,416 extension; [catalog](../PYTHON_CATALOG.md).
