# P05 — Stack, queue và monotonic stack

**Trước bài:** F02/P01. **Tags:** `stack`, `queue`, `monotonic-stack`.

```text
Stack LIFO: push a,b,c → pop c,b,a   # undo, nested parentheses
Queue FIFO: put  a,b,c → get a,b,c   # breadth-first traversal
```

Python list append/pop ở cuối dùng làm stack; queue dùng `collections.deque`
append/popleft. `list.pop(0)` dịch các elements O(n), có thể biến traversal thành O(n²).

Parentheses invariant: stack lưu các opening brackets chưa matched theo thứ tự
lồng nhau. Gặp closing phải match **top**, không chỉ đếm tổng số opening/closing.
`([)]` có counts cân bằng nhưng sai nesting.

Monotonic stack giữ candidates theo thứ tự value để tìm next greater/smaller.
Với temperatures[30,35,32,40], giữ **indices**, để tính khoảng cách.

```text
i value  stack trước       pop được giải đáp       stack sau
0 30     []                                      [0]
1 35     [0]               answer[0]=1            [1]
2 32     [1]                                     [1,2]
3 40     [1,2]             answer[2]=1,[1]=2      [3]
Cuối: answer=[1,2,1,0]. Index3 không có greater phía sau.
```

Invariant: stack temperatures không tăng, các indices chưa có strictly greater
value bên phải. Mỗi index push/pop tối đa một lần → O(n) total dù có nested while.

```python
# study-check: p05-monotonic
def waits(values):
    answer, stack = [0] * len(values), []
    for i, value in enumerate(values):
        while stack and values[stack[-1]] < value:
            j = stack.pop()
            answer[j] = i - j
        stack.append(i)
    return answer


assert waits([30, 35, 32, 40]) == [1, 2, 1, 0]
assert waits([30, 30]) == [0, 0]
```

Equal values dùng `<` hay`<=` phụ thuộc strictly greater/non-smaller contract.
Min-stack lưu prefix minimum cùng mỗi push; pop khôi phục minimum cũ. Reverse
Polish dùng stack, chú ý operand order và integer division contract.
**Checkpoint:** giải thích vì sao monotonic stack không pop equal temperature.
Bài: LC20,155,150,739; LC84 là stretch. [deque docs](https://docs.python.org/3.11/library/collections.html#collections.deque).
