"""Usage: python3 -B check.py /path/to/trial.py"""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations, product
from random import Random
import sys

from competitor import competitor


def same(left, right):
    assert type(left) is type(right)
    if type(left) is tuple:
        assert len(left) == len(right)
        for x, y in zip(left, right):
            same(x, y)
    else:
        assert type(left) in (bytes, int) and left == right


def verify(target, payload):
    expected = target.direct(payload)
    same(target.strong(payload), expected)
    same(target.optimized(payload), expected)
    answer = competitor(payload)
    same(answer, expected)
    kind, rows = payload
    same(competitor((kind, rows[::-1])), expected[::-1])
    same(answer, expected)
    return answer


def all_paths(grid):
    best = 11 * 255
    for down in combinations(range(10), 5):
        cost, pos = grid[0], 0
        for step in range(10):
            pos += 6 if step in down else 1
            cost += grid[pos]
        best = min(best, cost)
    return best


def extra(target, seed):
    random = Random(seed).random
    for kind, n in (("stencil", 64), ("toll", 36)):
        rows = []
        for _ in range(16):
            base = bytes(int(80 * random()) for _ in range(n))
            for offset in (176, 0, 83, 176):
                rows.append(bytes(x + offset for x in base))
            rows.append(bytes(int(256 * random()) for _ in range(n)))
        # A one-byte radix without guard space can confuse these two rows.
        rows.extend((bytes([0, 255, 0] + [0] * (n - 3)),
                     bytes([1, 0, 2] + [1] * (n - 3))))
        result = verify(target, (kind, tuple(rows)))
        if kind == "toll":
            same(result, tuple(map(all_paths, rows)))


def main():
    spec = spec_from_file_location("review_target", sys.argv[1])
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    for seed in (1, 2):
        for key, payload in target.cases(seed).items():
            _, rows = payload
            verify(target, payload)
            classes = {tuple(x - row[0] for x in row) for row in rows}
            print(seed, key, "rows / distinct / shift classes",
                  len(rows), len(set(rows)), len(classes))
        extra(target, seed)
    for kind in ("rooms", "toll", "stencil"):
        verify(target, (kind, ()))

    pairs = tuple(combinations(range(4), 2))
    rows = [bytes(x for pair in entries for x in pair)
            for entries in product(pairs, repeat=3)]
    rows += [bytes(x + 252 for x in row) for row in rows]
    rows += [b"", bytes((0, 1)), bytes((1, 2)) * 300, b"",
             bytes((10, 20, 10, 20, 20, 25, 20, 25))]
    verify(target, ("rooms", tuple(rows)))

    tiles = [bytes(64), bytes([255]) * 64]
    for i in range(64):
        for delta in (7, 8, 9, 255):
            v = bytearray(64)
            v[i] = delta
            tiles.extend((bytes(v), bytes(255 - x for x in v)))
    verify(target, ("stencil", tuple(tiles)))
    print("Full answers, types, ordering and retained replies passed.")


if __name__ == "__main__":
    main()
