# P12 — Graph, BFS/DFS và visited

**Trước bài:** P05/P07. **Tags:** `graph`, `matrix`, `dfs`, `bfs`, `multi-source-bfs`.
Graph G=(V,E) có vertices và edges; phải biết directed/undirected và edge weights.
Matrix grid là implicit graph: cells là nodes, adjacency phải định nghĩa4 hay8 hướng.

```text
Directed: A→B, A→C, B→C, C→A
BFS từ A:
queue trước  pop  thêm chưa seen   distance
[A]           A    B,C            A0,B1,C1
[B,C]         B    không (C seen)
[C]           C    không (A seen)
```

Mark visited khi enqueue để node không bị đưa vào queue nhiều lần. BFS invariant:
queue xử lý nodes theo nondecreasing distance; first discovery là shortest **số
edges** khi các edges có cùng cost. Không áp trực tiếp cho weighted graph.

```python
# study-check: p12-bfs
from collections import deque


def distances(graph, start):
    queue, distance = deque([start]), {start: 0}
    while queue:
        node = queue.popleft()
        for neighbor in graph.get(node, []):
            if neighbor not in distance:
                distance[neighbor] = distance[node] + 1
                queue.append(neighbor)
    return distance


assert distances({"a": ["b", "c"], "b": ["c"], "c": ["a"]}, "a") == {
    "a": 0,
    "b": 1,
    "c": 1,
}
```

Adjacency-list traversal O(V+E), auxiliary O(V). Adjacency matrix scan có thể
O(V²). DFS phù hợp reachability/components; path đầu tiên DFS thấy không bảo đảm
shortest. Number-of-islands: với mỗi land chưa visited, bắt đầu traversal và
tăng component count một; không chỉ đếm land cells.

Multi-source BFS: khởi tạo **tất cả** sources ở distance0. Một layer biểu diễn
một time step nếu propagation đồng thời và mỗi edge mất cùng thời gian.

**Bẫy:** dùng visited theo value của node thay vì identity; với clone graph cần
map original node→clone để giữ cả edges/cycles và tránh tạo clone trùng.
**Checkpoint:** vẽ graph rời rạc/có cycle và explain visited invariant.
Bài: LC200,994,133; [catalog](../PYTHON_CATALOG.md).
