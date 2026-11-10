# P10 — Recursion tree và backtracking

**Trước bài:** P06/P07. **Tags:** `backtracking`, `recursion`, `dfs`, `matrix`.
Backtracking duyệt không gian quyết định: chọn → đi sâu → hoàn tác lựa chọn.
State phải đủ xác định future choices, và branch phải tiến tới base case.

```text
Subsets của[a,b]: mỗi phần tử chọn/không chọn
                []
       bỏ a /          \ lấy a
          []             [a]
    bỏ b / \ lấy b    bỏ b / \ lấy b
        [] [b]           [a] [a,b]
```

Invariant tại index i: path chỉ chứa các choices từ positions<i; suffix chưa
quyết định. Append **copy** vào result vì path còn được sửa ở nhánh tiếp theo.

```python
# study-check: p10-subsets
def subsets(values):
    result, path = [], []

    def visit(i):
        if i == len(values):
            result.append(path.copy())
            return
        visit(i + 1)
        path.append(values[i])
        visit(i + 1)
        path.pop()

    visit(0)
    return result


assert subsets([1, 2]) == [[], [2], [1], [1, 2]]
assert subsets([]) == [[]]
```

2**n leaves; sao chép subsets khiến output time/space Θ(n*2**n) trong worst case.
Auxiliary call/path space O(n), tách khỏi output. Permutations có n! leaves;
không thể hứa O(n²) nếu phải xuất mọi permutation.

Pruning chỉ bỏ branch khi chứng minh không có đáp án hợp lệ. Sum vượt target
chỉ là prune an toàn trong variant mà remaining values không âm. Word Search
đánh dấu visited **trên current path**, rồi undo khi quay lại; không dùng global
visited từ graph reachability cho mọi path.

**Bẫy:** quên pop/undo làm choices của nhánh trước rò sang nhánh sau. Equal input
values cần policy unique outputs; skip duplicates chỉ ở đúng decision level.
**Checkpoint:** vẽ tree với n=2, xác định state, base case và undo.
Bài: LC78,46,39,79; [catalog](../PYTHON_CATALOG.md).
