# P14 — Bit patterns, math và prefix trie

**Trước bài:** F00/P01 cho phần bits/math; P07 trước phần trie; P11 khi dùng DP
cho counting-bits. Đây là ba nhóm mở rộng riêng; không phải mọi bài
math dùng bit, hoặc mọi bài string cần trie.

## Bits và XOR

XOR có a^a=0, a^0=a, associative và commutative. Nếu mọi value xuất hiện **đúng
hai lần**, trừ một value đúng một lần, XOR toàn bộ trả value đó.

```text
[6,2,6] → (6^6)^2 → 0^2 → 2
[1,2,3] → 0: không thỏa pair contract, không thể gọi0 là unique element.

n=12:      1100
n-1=11:    1011
n&(n-1):   1000   # xóa bit1 thấp nhất
```

```python
# study-check: p14-bits
def ones(n):
    if n < 0:
        raise ValueError("Require nonnegative integer or an explicit fixed width")
    count = 0
    while n:
        n &= n - 1
        count += 1
    return count


assert ones(12) == 2 and ones(0) == 0
assert 6 ^ 2 ^ 6 == 2
```

Loop số lần bằng popcount, bounded integers có bit ops O(1) theo word model.
Python negative ints không có finite unsigned bit representation nếu chưa chọn
width; đừng dùng loop này trực tiếp cho số âm.

## Math và exponentiation

Exponentiation by squaring: x**n=(x*x)**(n//2), nhân thêm x nếu n odd.
Exponent không âm giảm một nửa → O(log n) multiplications, chi phí big numbers
tính riêng. n<0 đổi reciprocal nếu x≠0; 0**negative không hợp lệ.
Happy-number simulation cần detect repeated state bằng set hoặc fast/slow;
chỉ loop tới1 mà không track cycle có thể không terminate.

## Trie

Trie lưu một prefix theo path các characters. Terminal marker phân biệt complete
word với prefix; không dùng node existence thay cho exact membership.

```text
root
 └─ c
    └─ a
       ├─ r* ─ t*   words "car", "cart"
       └─ t*         word  "cat"
* = end-of-word. prefix "ca" có path nhưng chưa phải stored word.
```

Insert/search word length L dùng O(L) edge lookups average với dict children.
Memory phụ thuộc tổng prefix nodes và representation. Wildcard search có thể
branch exponential theo số wildcards/alphabet, không còn O(L) guarantee.
**Checkpoint:** nói width trong bit problem, exponent base case, và exact/prefix
search contract. Bài: LC136,191,338,190,268,67,50,202,208,211.
[Python bit semantics](https://docs.python.org/3.11/library/stdtypes.html#bitwise-operations-on-integer-types).
