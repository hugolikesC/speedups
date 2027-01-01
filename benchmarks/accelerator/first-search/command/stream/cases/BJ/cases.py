"""Dense matches followed by lookalikes can expose stale per-file hit bits.

Repeat nearly identical blocks, switch one detail, then bring the original
back. Similar queries also follow the frequent ones, so retiring a whole
bucket on its first hit could hide a later match.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    symbols = bytes(rng.sample(range(32, 127), 19))
    left, right = symbols[1:10], symbols[10:]
    a, b = symbols[:1], bytes([symbols[0] + 128])
    zero, high = b"\x00", b"\xff"

    # The distinguishing interior byte changes only its high bit.
    good, near = left + a + right, left + b + right
    windows = tuple(left[-i:] + flag + right[:j] for flag in (a, b)
                    for i in range(2, 10) for j in range(2, 10))
    files = (good * 800, near * 800, b"", good * 350 + near * 350, good * 200)
    yield files, windows + (left + right, windows[0])

    # All short pieces recur. The gap between markers is off by one.
    width = rng.randint(96, 111)
    good, near = zero + a * width, zero + a * (width - 1)
    terms = tuple(zero + a * gap + zero + a * k
                  for gap in (width, width + 1) for k in range(96))
    yield (good * 200, near * 200, good * 80 + near * 80), terms

    # A different suffix is valid for each code. Every suffix occurs often.
    codes = rng.sample(range(1000, 10000), 192)
    groups = [tuple(f"P/{code}/{(i + shift) % 3}|".encode("ascii")
                    for i, code in enumerate(codes)) for shift in range(3)]
    good, near = b"".join(groups[0]), b"".join(groups[1])
    files = (good * 9, near * 9, near * 4 + good * 4, good[:-1])
    yield files, groups[0] + groups[2] + groups[1] + groups[0][::3]

    # Duplicates on both sides of the output, with reversed byte neighbours.
    good, near = a + zero + b + high, a + high + b + zero
    hits = (a, zero, b, high, a + zero, zero + b, b + high, high + a)
    others = (a + b, zero + high, b + a, high + zero, a + high, high + b, b + zero, zero + a)
    yield (good * 3100, near * 3100, good * 500, near * 500), hits * 256 + others * 256

    # Full-length matches overlap every four bytes until an interior change.
    block = left[:4] * 256
    cut = rng.randint(320, 700)
    edited = block[:cut] + zero + block[cut + 1:]
    terms = tuple(data[:n] for data in (block, edited) for n in range(995, 1025))
    # Keep faults 992 bytes apart so even the shortest window encounters one.
    files = (block * 20, edited[:992] * 20, block[:1023], block * 4)
    yield files, terms + (block[:-1] + high,)

    # Many suffixes end together. Split the last byte across two documents.
    unit = right[:3]
    good, near = unit * 64 + zero + a, unit * 64 + zero + b
    suffixes = tuple(unit * n + zero + end for end in (a, high, b) for n in range(1, 65))
    files = (good * 12, near * 12, b"", good[:-1], good[-1:], good * 3 + near * 3)
    yield files * 8, suffixes + suffixes[::2]
