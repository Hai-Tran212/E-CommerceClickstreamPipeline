# F00 — Bit, binary và phạm vi biểu diễn

**Biết trước:** cộng và lũy thừa số nguyên. **Tags:** `binary`, `bit-manipulation`.

Bit có hai giá trị 0/1. Một byte có 8 bits. Với unsigned bits b[k]..b[0], giá trị
là tổng `b[i] × 2**i`. Vị trí, không phải hình dạng chữ số, quyết định trọng số.

```text
Trọng số: 128 64 32 16  8 4 2 1
Bits:       0  0  0  0  1 1 0 1
Đóng góp:                  8+4+0+1 = 13

Đổi 13 sang binary bằng chia 2:
n     thương   dư
13       6     1 ┐
 6       3     0 │ đọc dư từ dưới lên: 1101
 3       1     1 │
 1       0     1 ┘
```

Unsigned w bits biểu diễn `0..2**w-1`. Với **fixed-width two's complement**, bit
cao nhất có trọng số âm: `-b[w-1]*2**(w-1) + tổng các bits còn lại`.

```text
8-bit 11111101 = -128 + 64+32+16+8+4+1 = -3
      00000011 =  3
Invert00000011 → 11111100; thêm 1 → 11111101
Phạm vi signed 8-bit: -128..127; không phải -255..255.
```

Đây là mô hình fixed-width để hiểu representation. Python `int` có độ dài tùy
nhu cầu bộ nhớ; `127 + 1` là128, không overflow sang-128. Muốn mô phỏng unsigned
8-bit, phải khai báo việc mask `x & 255`. Bitwise với Python ints được định nghĩa
như two's complement có vô hạn sign bits; `~x = -x-1`.

| a | b | a & b | a \| b | a ^ b |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 0 |
| 0 | 1 | 0 | 1 | 1 |
| 1 | 0 | 0 | 1 | 1 |
| 1 | 1 | 1 | 1 | 0 |

```python
# study-check: f00-binary
assert int("1101", 2) == 13
assert 13 & 1 == 1
assert 13 >> 1 == 6
assert (13 << 1) == 26
assert ~3 == -4
assert ((~3) & 255) == 252
assert 127 + 1 == 128
```

`>>1` với số không âm là floor division cho2; `<<1` nhân2. Với Python số âm,
right shift vẫn theo floor division; đừng áp thuật toán unsigned mà quên width.
Trong phân tích thuật toán trên số rất lớn, phép bit không mặc nhiên O(1): cost
phụ thuộc số bits. Bài nhập môn thường dùng mô hình số nguyên có width bị chặn.

**Phản ví dụ:** `~0` trong Python là-1; không phải255 nếu chưa giới hạn8 bits.
**Checkpoint:** tự đổi10 sang binary; giải thích vì sao unsigned8-bit không chứa256.
Tiếp [F01](F01_values_memory.md), sau đó [P14](P14_bits_math_trie.md).

Nguồn semantics: [Python integer bitwise operations](https://docs.python.org/3.11/library/stdtypes.html#bitwise-operations-on-integer-types).
