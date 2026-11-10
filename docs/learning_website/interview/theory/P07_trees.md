# P07 — Tree, DFS, BFS và BST

**Trước bài:** P05/P06; hiểu recursion call frame. **Tags:** `tree`, `bst`, `dfs`, `bfs`, `recursion`, `divide-and-conquer`.

```text
       4          Preorder:  4,2,1,3,6  # node,left,right
      / \         Inorder:   1,2,3,4,6  # left,node,right
     2   6        Postorder: 1,3,2,6,4  # left,right,node
    / \           BFS:      [4] → [2,6] → [1,3]
   1   3
```

DFS recursion: mỗi call trả kết quả của subtree, không dựa một biến global chưa
định nghĩa. Height convention phải rõ: ở đây empty=0, leaf=1.

```python
# study-check: p07-tree
# Node biểu diễn bằng tuple(value,left,right), empty=None.
def height(node):
    if node is None:
        return 0
    return 1 + max(height(node[1]), height(node[2]))


tree = (4, (2, (1, None, None), (3, None, None)), (6, None, None))
assert height(tree) == 3
```

DFS time O(n), call stack O(h); h có thể n với skewed tree, không luôn log n.
Python có recursion limit; iterative stack là lựa chọn khi depth lớn. BFS dùng
deque, thêm children và xử lý đúng số nodes của current level; space O(max width).

BST invariant: **mọi** key subtree trái < node < mọi key subtree phải theo policy
không cho duplicates. Kiểm child trực tiếp không đủ:

```text
   5
    \
     8
    /
   4   # 4<8 nhưng nằm trong right subtree của5 → invalid BST.
```

Validation truyền open bounds(lo,hi) xuống recursion. Inorder sorted là hệ quả
BST contract; binary tree bất kỳ không có tính chất đó. Kth smallest cần đếm
inorder visits; diameter qua node là left_height+right_height tính theo edges.
**Checkpoint:** phân biệt height O(h) với total traversal O(n), DFS với BFS state.
Bài: LC104,226,543,102,98,230,235; [catalog](../PYTHON_CATALOG.md).
