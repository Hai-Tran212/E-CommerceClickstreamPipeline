# Python / algorithms — 86 bài LeetCode

Metadata đối chiếu trang problem chính thức ngày **10/11/2026**. Tags và tiers là
curriculum tự biên soạn. Mở link để đọc full contract/constraints; chưa có nghĩa
đã submit Accepted hoặc có local judge cho bài LeetCode này.

Đọc [roadmap](ROADMAP.md) và [theory](README.md) trước. Core ưu tiên nền tảng;
extension học sau core; stretch tự chọn. Difficulty dưới đây là nhãn LeetCode,
không đồng nhất với thứ tự prerequisites của curriculum.

| ID / Bài gốc | Difficulty | Tier | Learning tags | Theory trước bài |
|---|---|---|---|---|
| [1. Two Sum](https://leetcode.com/problems/two-sum/) | Easy | core | `array`, `hash-map` | [P01](theory/P01_arrays_hashing.md) |
| [217. Contains Duplicate](https://leetcode.com/problems/contains-duplicate/) | Easy | core | `array`, `hash-set` | [P01](theory/P01_arrays_hashing.md) |
| [242. Valid Anagram](https://leetcode.com/problems/valid-anagram/) | Easy | core | `hash-map`, `string`, `counting` | [P01](theory/P01_arrays_hashing.md) |
| [49. Group Anagrams](https://leetcode.com/problems/group-anagrams/) | Medium | core | `hash-map`, `string`, `sorting` | [P01](theory/P01_arrays_hashing.md) |
| [347. Top K Frequent Elements](https://leetcode.com/problems/top-k-frequent-elements/) | Medium | core | `hash-map`, `heap`, `top-k`, `bucket-sort` | [P08](theory/P08_heap_topk.md) |
| [238. Product of Array Except Self](https://leetcode.com/problems/product-of-array-except-self/) | Medium | core | `array`, `prefix-sum` | [P03](theory/P03_windows_prefix.md) |
| [128. Longest Consecutive Sequence](https://leetcode.com/problems/longest-consecutive-sequence/) | Medium | core | `hash-set`, `array` | [P01](theory/P01_arrays_hashing.md) |
| [125. Valid Palindrome](https://leetcode.com/problems/valid-palindrome/) | Easy | core | `string`, `two-pointers` | [P02](theory/P02_two_pointers.md) |
| [167. Two Sum II - Input Array Is Sorted](https://leetcode.com/problems/two-sum-ii-input-array-is-sorted/) | Medium | core | `array`, `two-pointers` | [P02](theory/P02_two_pointers.md) |
| [15. 3Sum](https://leetcode.com/problems/3sum/) | Medium | core | `sorting`, `two-pointers` | [P02](theory/P02_two_pointers.md) |
| [11. Container With Most Water](https://leetcode.com/problems/container-with-most-water/) | Medium | core | `two-pointers`, `greedy` | [P02](theory/P02_two_pointers.md) |
| [42. Trapping Rain Water](https://leetcode.com/problems/trapping-rain-water/) | Hard | stretch | `two-pointers`, `monotonic-stack` | [P05](theory/P05_stack_queue.md) |
| [121. Best Time to Buy and Sell Stock](https://leetcode.com/problems/best-time-to-buy-and-sell-stock/) | Easy | core | `array`, `greedy` | [P09](theory/P09_intervals_greedy.md) |
| [3. Longest Substring Without Repeating Characters](https://leetcode.com/problems/longest-substring-without-repeating-characters/) | Medium | core | `string`, `sliding-window`, `hash-map` | [P03](theory/P03_windows_prefix.md) |
| [424. Longest Repeating Character Replacement](https://leetcode.com/problems/longest-repeating-character-replacement/) | Medium | extension | `string`, `sliding-window`, `counting` | [P03](theory/P03_windows_prefix.md) |
| [567. Permutation in String](https://leetcode.com/problems/permutation-in-string/) | Medium | core | `string`, `sliding-window`, `counting` | [P03](theory/P03_windows_prefix.md) |
| [76. Minimum Window Substring](https://leetcode.com/problems/minimum-window-substring/) | Hard | stretch | `string`, `sliding-window`, `hash-map` | [P03](theory/P03_windows_prefix.md) |
| [643. Maximum Average Subarray I](https://leetcode.com/problems/maximum-average-subarray-i/) | Easy | core | `array`, `sliding-window` | [P03](theory/P03_windows_prefix.md) |
| [560. Subarray Sum Equals K](https://leetcode.com/problems/subarray-sum-equals-k/) | Medium | core | `array`, `prefix-sum`, `hash-map` | [P03](theory/P03_windows_prefix.md) |
| [724. Find Pivot Index](https://leetcode.com/problems/find-pivot-index/) | Easy | core | `array`, `prefix-sum` | [P03](theory/P03_windows_prefix.md) |
| [20. Valid Parentheses](https://leetcode.com/problems/valid-parentheses/) | Easy | core | `string`, `stack` | [P05](theory/P05_stack_queue.md) |
| [155. Min Stack](https://leetcode.com/problems/min-stack/) | Medium | core | `stack`, `design` | [P05](theory/P05_stack_queue.md) |
| [150. Evaluate Reverse Polish Notation](https://leetcode.com/problems/evaluate-reverse-polish-notation/) | Medium | core | `stack`, `math` | [P05](theory/P05_stack_queue.md) |
| [739. Daily Temperatures](https://leetcode.com/problems/daily-temperatures/) | Medium | core | `stack`, `monotonic-stack` | [P05](theory/P05_stack_queue.md) |
| [84. Largest Rectangle in Histogram](https://leetcode.com/problems/largest-rectangle-in-histogram/) | Hard | stretch | `stack`, `monotonic-stack` | [P05](theory/P05_stack_queue.md) |
| [704. Binary Search](https://leetcode.com/problems/binary-search/) | Easy | core | `array`, `binary-search` | [P04](theory/P04_binary_search.md) |
| [35. Search Insert Position](https://leetcode.com/problems/search-insert-position/) | Easy | core | `array`, `binary-search` | [P04](theory/P04_binary_search.md) |
| [74. Search a 2D Matrix](https://leetcode.com/problems/search-a-2d-matrix/) | Medium | core | `matrix`, `binary-search` | [P04](theory/P04_binary_search.md) |
| [153. Find Minimum in Rotated Sorted Array](https://leetcode.com/problems/find-minimum-in-rotated-sorted-array/) | Medium | core | `array`, `binary-search` | [P04](theory/P04_binary_search.md) |
| [33. Search in Rotated Sorted Array](https://leetcode.com/problems/search-in-rotated-sorted-array/) | Medium | core | `array`, `binary-search` | [P04](theory/P04_binary_search.md) |
| [875. Koko Eating Bananas](https://leetcode.com/problems/koko-eating-bananas/) | Medium | extension | `binary-search`, `monotone-predicate` | [P04](theory/P04_binary_search.md) |
| [206. Reverse Linked List](https://leetcode.com/problems/reverse-linked-list/) | Easy | core | `linked-list`, `pointers` | [P06](theory/P06_linked_lists.md) |
| [21. Merge Two Sorted Lists](https://leetcode.com/problems/merge-two-sorted-lists/) | Easy | core | `linked-list`, `two-pointers` | [P06](theory/P06_linked_lists.md) |
| [141. Linked List Cycle](https://leetcode.com/problems/linked-list-cycle/) | Easy | core | `linked-list`, `fast-slow-pointers` | [P06](theory/P06_linked_lists.md) |
| [19. Remove Nth Node From End of List](https://leetcode.com/problems/remove-nth-node-from-end-of-list/) | Medium | core | `linked-list`, `two-pointers` | [P06](theory/P06_linked_lists.md) |
| [23. Merge k Sorted Lists](https://leetcode.com/problems/merge-k-sorted-lists/) | Hard | stretch | `linked-list`, `heap`, `divide-and-conquer` | [P08](theory/P08_heap_topk.md) |
| [104. Maximum Depth of Binary Tree](https://leetcode.com/problems/maximum-depth-of-binary-tree/) | Easy | core | `tree`, `dfs`, `recursion` | [P07](theory/P07_trees.md) |
| [226. Invert Binary Tree](https://leetcode.com/problems/invert-binary-tree/) | Easy | core | `tree`, `dfs`, `recursion` | [P07](theory/P07_trees.md) |
| [543. Diameter of Binary Tree](https://leetcode.com/problems/diameter-of-binary-tree/) | Easy | core | `tree`, `dfs`, `recursion` | [P07](theory/P07_trees.md) |
| [102. Binary Tree Level Order Traversal](https://leetcode.com/problems/binary-tree-level-order-traversal/) | Medium | core | `tree`, `bfs`, `queue` | [P07](theory/P07_trees.md) |
| [98. Validate Binary Search Tree](https://leetcode.com/problems/validate-binary-search-tree/) | Medium | core | `tree`, `bst`, `dfs` | [P07](theory/P07_trees.md) |
| [230. Kth Smallest Element in a BST](https://leetcode.com/problems/kth-smallest-element-in-a-bst/) | Medium | core | `tree`, `bst`, `dfs` | [P07](theory/P07_trees.md) |
| [235. Lowest Common Ancestor of a Binary Search Tree](https://leetcode.com/problems/lowest-common-ancestor-of-a-binary-search-tree/) | Medium | core | `tree`, `bst` | [P07](theory/P07_trees.md) |
| [199. Binary Tree Right Side View](https://leetcode.com/problems/binary-tree-right-side-view/) | Medium | extension | `tree`, `bfs`, `dfs` | [P07](theory/P07_trees.md) |
| [105. Construct Binary Tree from Preorder and Inorder Traversal](https://leetcode.com/problems/construct-binary-tree-from-preorder-and-inorder-traversal/) | Medium | extension | `tree`, `recursion`, `divide-and-conquer` | [P07](theory/P07_trees.md) |
| [215. Kth Largest Element in an Array](https://leetcode.com/problems/kth-largest-element-in-an-array/) | Medium | core | `array`, `heap`, `quickselect` | [P08](theory/P08_heap_topk.md) |
| [703. Kth Largest Element in a Stream](https://leetcode.com/problems/kth-largest-element-in-a-stream/) | Easy | core | `heap`, `stream`, `design` | [P08](theory/P08_heap_topk.md) |
| [973. K Closest Points to Origin](https://leetcode.com/problems/k-closest-points-to-origin/) | Medium | core | `heap`, `sorting`, `top-k` | [P08](theory/P08_heap_topk.md) |
| [295. Find Median from Data Stream](https://leetcode.com/problems/find-median-from-data-stream/) | Hard | stretch | `heap`, `stream`, `design` | [P08](theory/P08_heap_topk.md) |
| [56. Merge Intervals](https://leetcode.com/problems/merge-intervals/) | Medium | core | `intervals`, `sorting` | [P09](theory/P09_intervals_greedy.md) |
| [57. Insert Interval](https://leetcode.com/problems/insert-interval/) | Medium | core | `intervals`, `array` | [P09](theory/P09_intervals_greedy.md) |
| [435. Non-overlapping Intervals](https://leetcode.com/problems/non-overlapping-intervals/) | Medium | core | `intervals`, `greedy`, `sorting` | [P09](theory/P09_intervals_greedy.md) |
| [452. Minimum Number of Arrows to Burst Balloons](https://leetcode.com/problems/minimum-number-of-arrows-to-burst-balloons/) | Medium | extension | `intervals`, `greedy`, `sorting` | [P09](theory/P09_intervals_greedy.md) |
| [55. Jump Game](https://leetcode.com/problems/jump-game/) | Medium | core | `array`, `greedy` | [P09](theory/P09_intervals_greedy.md) |
| [45. Jump Game II](https://leetcode.com/problems/jump-game-ii/) | Medium | extension | `array`, `greedy` | [P09](theory/P09_intervals_greedy.md) |
| [53. Maximum Subarray](https://leetcode.com/problems/maximum-subarray/) | Medium | core | `array`, `kadane`, `dp` | [P11](theory/P11_dynamic_programming.md) |
| [78. Subsets](https://leetcode.com/problems/subsets/) | Medium | core | `backtracking`, `array` | [P10](theory/P10_backtracking.md) |
| [46. Permutations](https://leetcode.com/problems/permutations/) | Medium | core | `backtracking`, `array` | [P10](theory/P10_backtracking.md) |
| [39. Combination Sum](https://leetcode.com/problems/combination-sum/) | Medium | core | `backtracking`, `array` | [P10](theory/P10_backtracking.md) |
| [79. Word Search](https://leetcode.com/problems/word-search/) | Medium | extension | `backtracking`, `matrix`, `dfs` | [P10](theory/P10_backtracking.md) |
| [70. Climbing Stairs](https://leetcode.com/problems/climbing-stairs/) | Easy | core | `dp`, `memoization` | [P11](theory/P11_dynamic_programming.md) |
| [198. House Robber](https://leetcode.com/problems/house-robber/) | Medium | core | `dp`, `array` | [P11](theory/P11_dynamic_programming.md) |
| [322. Coin Change](https://leetcode.com/problems/coin-change/) | Medium | core | `dp`, `unbounded-knapsack` | [P11](theory/P11_dynamic_programming.md) |
| [300. Longest Increasing Subsequence](https://leetcode.com/problems/longest-increasing-subsequence/) | Medium | extension | `dp`, `binary-search` | [P11](theory/P11_dynamic_programming.md) |
| [1143. Longest Common Subsequence](https://leetcode.com/problems/longest-common-subsequence/) | Medium | extension | `dp`, `string`, `matrix` | [P11](theory/P11_dynamic_programming.md) |
| [416. Partition Equal Subset Sum](https://leetcode.com/problems/partition-equal-subset-sum/) | Medium | extension | `dp`, `knapsack` | [P11](theory/P11_dynamic_programming.md) |
| [62. Unique Paths](https://leetcode.com/problems/unique-paths/) | Medium | core | `dp`, `matrix` | [P11](theory/P11_dynamic_programming.md) |
| [200. Number of Islands](https://leetcode.com/problems/number-of-islands/) | Medium | core | `graph`, `matrix`, `dfs`, `bfs` | [P12](theory/P12_graph_traversal.md) |
| [994. Rotting Oranges](https://leetcode.com/problems/rotting-oranges/) | Medium | core | `graph`, `matrix`, `bfs`, `multi-source-bfs` | [P12](theory/P12_graph_traversal.md) |
| [133. Clone Graph](https://leetcode.com/problems/clone-graph/) | Medium | extension | `graph`, `dfs`, `bfs`, `hash-map` | [P12](theory/P12_graph_traversal.md) |
| [207. Course Schedule](https://leetcode.com/problems/course-schedule/) | Medium | core | `graph`, `topological-sort`, `cycle-detection` | [P13](theory/P13_graph_order_paths.md) |
| [210. Course Schedule II](https://leetcode.com/problems/course-schedule-ii/) | Medium | extension | `graph`, `topological-sort` | [P13](theory/P13_graph_order_paths.md) |
| [684. Redundant Connection](https://leetcode.com/problems/redundant-connection/) | Medium | extension | `graph`, `union-find`, `cycle-detection` | [P13](theory/P13_graph_order_paths.md) |
| [743. Network Delay Time](https://leetcode.com/problems/network-delay-time/) | Medium | extension | `graph`, `dijkstra`, `heap`, `shortest-path` | [P13](theory/P13_graph_order_paths.md) |
| [208. Implement Trie (Prefix Tree)](https://leetcode.com/problems/implement-trie-prefix-tree/) | Medium | extension | `trie`, `string`, `design` | [P14](theory/P14_bits_math_trie.md) |
| [211. Design Add and Search Words Data Structure](https://leetcode.com/problems/design-add-and-search-words-data-structure/) | Medium | extension | `trie`, `string`, `dfs`, `design` | [P14](theory/P14_bits_math_trie.md) |
| [136. Single Number](https://leetcode.com/problems/single-number/) | Easy | core | `bit-manipulation`, `array` | [P14](theory/P14_bits_math_trie.md) |
| [191. Number of 1 Bits](https://leetcode.com/problems/number-of-1-bits/) | Easy | core | `bit-manipulation` | [P14](theory/P14_bits_math_trie.md) |
| [338. Counting Bits](https://leetcode.com/problems/counting-bits/) | Easy | core | `bit-manipulation`, `dp` | [P14](theory/P14_bits_math_trie.md) |
| [190. Reverse Bits](https://leetcode.com/problems/reverse-bits/) | Easy | extension | `bit-manipulation` | [P14](theory/P14_bits_math_trie.md) |
| [268. Missing Number](https://leetcode.com/problems/missing-number/) | Easy | core | `math`, `bit-manipulation` | [P14](theory/P14_bits_math_trie.md) |
| [67. Add Binary](https://leetcode.com/problems/add-binary/) | Easy | core | `binary`, `string`, `simulation` | [P14](theory/P14_bits_math_trie.md) |
| [50. Pow(x, n)](https://leetcode.com/problems/powx-n/) | Medium | extension | `math`, `divide-and-conquer`, `recursion` | [P14](theory/P14_bits_math_trie.md) |
| [202. Happy Number](https://leetcode.com/problems/happy-number/) | Easy | extension | `math`, `hash-set`, `fast-slow-pointers` | [P14](theory/P14_bits_math_trie.md) |
| [75. Sort Colors](https://leetcode.com/problems/sort-colors/) | Medium | core | `array`, `sorting`, `two-pointers`, `three-way-partition` | [P15](theory/P15_sorting.md) |
| [912. Sort an Array](https://leetcode.com/problems/sort-an-array/) | Medium | core | `array`, `sorting`, `divide-and-conquer` | [P15](theory/P15_sorting.md) |

[Tags đầy đủ](TAGS.md) · [Nguồn/verification](SOURCES.md) · [Local original exercises](LOCAL_CHALLENGES.md).

