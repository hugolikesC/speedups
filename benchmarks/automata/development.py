"""Six visible profiles for the finite-state byte experiment."""
from random import Random


def tables(n, mode):
    def jump(q, b):
        if mode == "positions":
            return (q + 1) % n
        if mode == "mode":
            return (q + (b < 9)) % n
        if mode == "cycles":
            return (3*q + b) % n
        return 0 if b < 80 else (q+1) % n

    transitions = tuple(tuple(jump(q, b) for b in range(256)) for q in range(n))
    costs = tuple(tuple((b*(q+1) % 43) - 20 for b in range(256)) for q in range(n))
    return transitions, costs


def cases(seed):
    rng = Random(seed)
    results = {}
    for name, n, size, kind in (
        ("typing", 3, 96000, "near"), ("jumps", 8, 76000, "scattered"),
        ("lane-shift", 16, 42000, "positions"), ("rare-changes", 2, 115000, "mode"),
        ("permutations", 8, 37000, "cycles"), ("fresh", 1, 65536, "bulk"),
    ):
        data = rng.randbytes(size)
        cursor = size // 2
        edits = []
        for i in range(68):
            at = rng.randrange(size-128)
            if kind == "near":
                at = min(size-128, max(0, cursor+rng.randrange(-9, 10)))
            elif kind in ("mode", "positions"):
                at //= 8
            count = 0 if i % 4 == 0 else rng.randrange(1, 20)
            new = b"" if i % 4 == 1 else rng.randbytes(rng.randrange(1, 32))
            if i >= 4 and kind == "bulk" and i % 7:
                at, count, new = 0, size, rng.randbytes(65536+rng.randrange(1024))
            elif i >= 4 and kind == "scattered" and i % 6 == 0:
                count = min(4096, size-at)
                new = rng.randbytes(count+rng.randrange(260))
            edits.append((at, at+count, new))
            size += len(new)-count
            cursor = at + len(new)
        results[name] = (data, *tables(n, kind), edits)
    return results
