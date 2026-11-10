# Roadmap và checkpoints

## Đi từ nền tảng

| Bước | Theory | Chứng minh hiểu trước challenge |
|---|---|---|
| 0 | [F00 binary](theory/F00_binary.md) | Đổi13 sang bits; nói width và unsigned/signed |
| 1 | [F01 values](theory/F01_values_memory.md), [F04 Python basics](theory/F04_python_basics.md) | Vẽ alias graph; trace if/loop/return; phân biệt Decimal từ string/float |
| 2 | [F02 correctness/cost](theory/F02_correctness_cost.md) | Contract, một invariant, termination và cost model |
| 3 | [F03 relational model](theory/F03_relational_model.md) | Row grain, bag semantics, keys, NULL và output order |

F00/F01 có các code examples để kiểm chứng bằng máy; quay lại chạy chúng sau F04
nếu còn mới với Python. Kiến thức biểu diễn được giải thích trước code syntax.

## Python / algorithms

| Thứ tự | Bài theory | Bài LeetCode core nên làm trước |
|---|---|---|
| 1 | [P01 arrays/hash](theory/P01_arrays_hashing.md) | 217 → 242 → 1 → 49 |
| 2 | [P02 two pointers](theory/P02_two_pointers.md) | 125 → 167 → 15 |
| 3 | [P03 windows/prefix](theory/P03_windows_prefix.md) | 643 → 3 → 724 → 560 |
| 4 | [P04 binary search](theory/P04_binary_search.md) | 704 → 35 → 74 → 153 |
| 5 | [P05 stack/queue](theory/P05_stack_queue.md) | 20 → 155 → 739 |
| 6 | [P06 linked lists](theory/P06_linked_lists.md) | 206 → 21 → 141 → 19 |
| 7 | [P07 trees](theory/P07_trees.md) | 104 → 226 → 102 → 98 |
| 8 | [P08 heap](theory/P08_heap_topk.md) | 703 → 215 → 347 |
| 9 | [P09 intervals/greedy](theory/P09_intervals_greedy.md) | 56 → 435 → 55 |
| 10 | [P10 backtracking](theory/P10_backtracking.md) | 78 → 46 → 39 |
| 11 | [P11 DP](theory/P11_dynamic_programming.md) | 70 → 198 → 62 → 322 |
| 12 | [P12 graph traversal](theory/P12_graph_traversal.md) | 200 → 994 |
| 13 | [P13 graph order/paths](theory/P13_graph_order_paths.md) | 207; sau đó210/684/743 extension |
| 14 | [P14 bits/math/trie](theory/P14_bits_math_trie.md) | 67 → 191 → 136; trie sau P07 |
| Bổ sung | [P15 sorting/stability](theory/P15_sorting.md) | 75 → 912; liên hệ347/215 |

Đây là reading order, không phải thứ tự thực thi code. P13 cần heap ở P08; P10
cần recursion; P11 cần nhận ra repeated states. Có thể học P14 bits ngay sau F00
và P01; trie phần sau của bài đòi tree/DFS.

## SQL

| Thứ tự | Theory | Bài nên bắt đầu |
|---|---|---|
| 1 | [S01 select/NULL](theory/S01_select_null.md) | 1757 → 584 → 595 |
| 2 | [S02 aggregate](theory/S02_aggregation.md) | 596 → 182 → 1934 |
| 3 | [S03 joins](theory/S03_joins.md) | 175 → 183 → 1280 |
| 4 | [S04 CTE/ranking](theory/S04_ranking_cte.md) | 178 → 184 → 185 → 176 |
| 5 | [S05 windows/time](theory/S05_window_frames_time.md) | 197 → 1204 → 1321 → 180 |
| 6 | [S06 sets/strings/dialects](theory/S06_sets_strings_dialects.md) | 1907 → 602 → 1667 → 1484 |
| 7 | [S07 indexes/transactions](theory/S07_indexes_transactions.md) | 196 trên disposable exercise DB |

Window function không được dạy như một function name đơn lẻ. Phải đọc được
partition, order, peers, frame và grain, rồi dự đoán output trên input có ties.

## Ưu tiên theo mục tiêu

- **Data-engineering intern:** SQL S01–S06, Python P01–P05/P08/P09; tiếp tục giữ
  project lessons về identity, reconciliation và recovery làm evidence.
- **General coding interview:** bổ sung linked lists/trees/graphs và DP core.
- **Stretch:** Hard problems, trie wildcard hoặc graph shortest paths sau core;
  không coi số lượng solved là thay thế khả năng explain correctness.

Mỗi topic: dự đoán tiny trace → làm một local original challenge → mở bài gốc
LeetCode → giải một biến thể/edge case → giải thích complexity và limitation.
Khả năng một chủ đề xuất hiện phụ thuộc vị trí/công ty; catalog không gán company
frequency hoặc hứa “học hết là đậu”.
