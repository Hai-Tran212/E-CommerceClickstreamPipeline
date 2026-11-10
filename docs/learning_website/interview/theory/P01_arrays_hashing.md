# P01 — Array/list, hashing và counting

**Trước bài:** F01/F02 và Python basics trong phase0. **Tags:** `array`, `hash-map`,
`hash-set`, `counting`, `string`, `sorting`. Hash map ánh xạ key→value; hash set
chỉ lưu membership. Key cần hashable; list không làm key trực tiếp được.

```text
Tìm hai vị trí tổng=9, a=[4,5,4]
i  x  cần   seen TRƯỚC     hành động
0  4   5    {}            lưu4→0
1  5   4    {4:0}         thấy4→trả(0,1)
```

Invariant: seen chỉ chứa các vị trí trước i. Check complement trước insert tránh
dùng chính phần tử hiện tại hai lần. Với[4,4], target8 cần hai positions khác nhau.

```python
# study-check: p01-hash
def pair(a, target):
    seen = {}
    for i, x in enumerate(a):
        if target - x in seen:
            return [seen[target - x], i]
        seen[x] = i
    return None


assert pair([4, 4], 8) == [0, 1]
assert pair([4], 8) is None
```

Time average O(n), space O(n), với bounded-cost hashes; hash collisions có thể
làm worst case khác. `in list` scan O(n), `in set/dict` average O(1).

```text
Counting signature: "aba" → {a:2,b:1}; "baa" giống signature.
Sorted signature:   "aba" → "aab"; cost mỗi word length k: O(k log k).
Fixed alphabet counts O(k) chỉ khi alphabet được giới hạn/đã định nghĩa.
```

Hai records cùng business fields nhưng khác IDs không phải duplicates theo
identity. Chọn set(tuple giá trị) hay dict theo ID phải xuất phát từ contract.
`dict.get(key,0)` dùng cho count, nhưng missing arrival và arrival0 là hai trạng
thái khác nhau trong project.

**Bẫy:** group anagrams bằng sum code points có collisions; "ad" và "bc" có cùng
sum nhưng khác counts. **Checkpoint:** chọn key thể hiện đúng equivalence relation.
Bài khởi đầu: LC1,217,242,49,128; [catalog](../PYTHON_CATALOG.md).
