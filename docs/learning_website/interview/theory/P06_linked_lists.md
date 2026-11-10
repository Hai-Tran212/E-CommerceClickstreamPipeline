# P06 — Linked list và thay references

**Trước bài:** F01, P02/P05. **Tags:** `linked-list`, `pointers`, `fast-slow-pointers`.
Linked list nối nodes bằng next references; khác contiguous Python list. Tìm node
thứ k cần đi qua k links O(k), không có index O(1) theo mô hình này.

```text
Ban đầu: prev=None, cur=A → B → C → None
Lưu nxt=B; cur.next=prev: A→None, cur vẫn A, nxt vẫn B
prev=A; cur=B
Lưu nxt=C; B.next=A: B→A→None
Cuối: prev=C→B→A→None, cur=None
```

Invariant: prev là reversed prefix; cur là đầu phần chưa xử lý. Phải lưu next
trước khi ghi đè link, nếu không mất đường tới remaining suffix.

```python
# study-check: p06-reverse
class Node:
    def __init__(self, value, next_node=None):
        self.value, self.next = value, next_node


def reverse(head):
    previous = None
    while head is not None:
        following = head.next
        head.next = previous
        previous, head = head, following
    return previous


head = reverse(Node(1, Node(2)))
assert (head.value, head.next.value, head.next.next) == (2, 1, None)
assert reverse(None) is None
```

Time O(n), extra space O(1), **mutates links**. Không khẳng định input list được
giữ nguyên. Dummy/sentinel node giúp thao tác xóa head giống xóa node giữa list.

Cycle detection: slow đi1, fast đi2. Trong finite acyclic list, fast chạm None.
Nếu có cycle, sau khi cả hai vào cycle, relative offset tăng1 modulo cycle length
nên sẽ gặp nhau. Chỉ dùng lý luận này khi next reference ổn định trong lúc chạy.

**Bẫy:** so node.value thay vì node identity để phát hiện cycle sẽ báo sai khi
có repeated values. **Checkpoint:** vẽ None/one-node/self-cycle trước khi code.
Bài: LC206,21,141,19; [catalog](../PYTHON_CATALOG.md).
