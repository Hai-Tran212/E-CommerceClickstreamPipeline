# P09 — Intervals, sorting và greedy proof

**Trước bài:** P02/P04. **Tags:** `intervals`, `sorting`, `greedy`.
Chọn semantics trước: closed[a,b] chứa b; half-open[a,b) không chứa b. Touching
intervals có overlap hay không phụ thuộc contract.

```text
Closed [1,3] và [3,5]: chung điểm3 → có overlap.
Half-open [1,3), [3,5): không chung điểm → có thể dùng phòng kế tiếp.

Merge closed intervals:
sorted: [1,4], [2,3], [6,8]
current=[1,4]; next.start≤current.end → end=max(4,3)=4
next=[6,8] có gap → emit[1,4], bắt đầu[6,8].
```

Invariant khi scan intervals sorted theo start: output trước current đã hoàn
chỉnh; chỉ current có thể overlap next. Sort O(n log n), scan O(n); output O(n).
Gán end=next.end mà không max làm sai nested interval như[1,9],[2,3].

Greedy cần **lý do lựa chọn cục bộ an toàn**. Với chọn nhiều intervals không
overlap nhất, chọn end nhỏ nhất trước: thay interval đầu của một optimum bằng
interval kết thúc sớm hơn không giảm chỗ dành cho phần còn lại (exchange argument).

```text
A=[0,10), B=[1,2), C=[2,3)
Chọn start sớm nhất → A: chỉ1 interval.
Chọn end sớm nhất   → B,C: được2.
```

Jump Game: giữ farthest reachable index. Trước xử lý i, nếu i>farthest thì không
thể vượt gap. Nếu reachable, cập nhật max(farthest,i+jump[i]). Chỉ đúng khi jumps
không âm và được chọn khoảng nhảy theo contract.

```python
# study-check: p09-greedy
def reachable(values):
    farthest = 0
    for i, jump in enumerate(values):
        if i > farthest:
            return False
        farthest = max(farthest, i + jump)
    return True


assert reachable([2, 0, 1])
assert not reachable([1, 0, 2])
```

**Checkpoint:** nêu exchange/dominance argument; “chọn cái lớn nhất” chưa phải
chứng minh. Bài: LC56,57,435,452,55,45; [catalog](../PYTHON_CATALOG.md).
