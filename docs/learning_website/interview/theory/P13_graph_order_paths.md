# P13 — Topological order, union-find và shortest paths

**Trước bài:** P08/P12. **Tags:** `topological-sort`, `cycle-detection`, `union-find`, `dijkstra`, `shortest-path`.

Topological order chỉ tồn tại cho directed acyclic graph. Với edge u→v, u phải
đứng trước v. Kahn: giữ indegree; lấy node indegree0 rồi giảm indegree neighbors.

```text
A→C, B→C, C→D
indegree: A0 B0 C2 D1
queue[A,B] → lấy A, C còn1
queue[B]   → lấy B, C còn0 → thêm C
queue[C]   → lấy C, D còn0 → thêm D
output A,B,C,D (B,A,C,D cũng hợp lệ)
```

Nếu processed<V sau khi queue rỗng thì phần còn lại chứa directed cycle; đừng
trả partial order như đáp án hoàn chỉnh. Cost O(V+E).

Union-find mô hình hóa disjoint components của **undirected connectivity**.
find cho representative; union nối hai roots, không nối hai node tùy ý.

```text
edges (1,2): {1,2}|{3}
      (2,3): {1,2,3}
      (1,3): roots đã giống → edge này tạo undirected cycle.
```

Union by size nối tree nhỏ dưới tree lớn: mỗi lần depth của node tăng, component
size ít nhất gấp đôi → depth O(log V). Path compression có thể cải thiện amortized
bound khi dùng cùng union-by-size/rank; proof nâng cao không bắt buộc cho intern.
Không dùng union-find thay directed cycle detection.

Dijkstra cần **nonnegative** edge weights. Min-heap giữ tentative distances;
pop một entry bằng current best rồi relax outgoing edges. Skip stale entries.

```text
A→B cost7, A→C cost2, C→B cost1
pop A0 → heap(C2,B7)
pop C2 → cải thiện B thành3 → heap(B3,B7)
pop B3 → finalized3
pop B7 → stale, bỏ
```

Khác BFS, không mark-final ngay khi enqueue lần đầu: B7 sẽ làm bỏ lỡ B3.
Với adjacency list + binary heap, thông dụng O((V+E) log V) cho simple graph
theo convention implementation phù hợp; lazy duplicate entries có thể diễn đạt
O((V+E) log(V+E)). Negative edges phá proof; dùng thuật toán khác nếu contract có.

**Checkpoint:** phân biệt directed dependency, undirected connectivity và weighted
distance. Bài: LC207,210,684,743; [catalog](../PYTHON_CATALOG.md).
