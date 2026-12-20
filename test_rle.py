"""Edge-case tests for main.encode, checked against a naive oracle.

Run with:  python3 test_rle.py
"""

import random

from main import encode


def oracle(data):
    out = []
    i = 0
    while i < len(data):
        j = i
        while j < len(data) and data[j] == data[i]:
            j += 1
        out.append(bytes((data[i],)) + str(j - i).encode())
        i = j
    return b"".join(out)


def check(data, expected=None):
    got = encode(data)
    want = oracle(data) if expected is None else expected
    assert got == want, (data[:60], len(data), got[:60], want[:60])


# Public examples from the bounty brief.
check(b"aaabbc", b"a3b2c1")
check(b"abcd", b"a1b1c1d1")
check(b"zzzzzzzzzz", b"z10")

# Basics: empty, single letter, returning letters, no merging.
check(b"", b"")
check(b"g", b"g1")
check(b"abba", b"a1b2a1")
check(b"abcdefghijklmnopqrstuvwxyz", b"a1b1c1d1e1f1g1h1i1j1k1l1m1"
      b"n1o1p1q1r1s1t1u1v1w1x1y1z1")

# Run lengths around every digit boundary and past one byte.
for length in (1, 2, 8, 9, 10, 11, 18, 19, 20, 21, 98, 99, 100, 101,
               254, 255, 256, 998, 999, 1000, 1001, 9999, 10000,
               65535, 65536, 99999, 100000, 900000):
    check(b"f" * length, b"f" + str(length).encode())
    check(b"a" * length + b"b" + b"a" * length)

# Long input taking the groupby path (average run length > 8) and
# long input taking the plain-loop path, both against the oracle.
check(b"".join(bytes((97 + i % 26,)) * 500 for i in range(400)))
check(b"wj" * 102500)
check((b"uvwxyzabcdefghijklmnopqrst" * 8000)[:200000])

# Seeded random lines over 2, 3 and 26 letters, run lengths 1..20,
# plus a mix with very long runs among short ones.
rng = random.Random(20261220)
for letters in (b"ab", b"abc", b"abcdefghijklmnopqrstuvwxyz"):
    for _ in range(30):
        parts = []
        prev = -1
        for _ in range(rng.randint(1, 3000)):
            letter = rng.choice([c for c in letters if c != prev])
            prev = letter
            parts.append(bytes((letter,)) * rng.randint(1, 20))
        check(b"".join(parts))
parts = []
prev = -1
for _ in range(20000):
    letter = rng.choice([c for c in b"abcdefghijklmnopqrstuvwxyz"
                         if c != prev])
    prev = letter
    length = rng.randint(100, 5000) if rng.random() < 0.01 \
        else rng.randint(1, 4)
    parts.append(bytes((letter,)) * length)
check(b"".join(parts))

print("all tests passed")
