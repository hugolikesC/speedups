"""Exercise the three decisions without relying on the speed of the host."""
from __future__ import annotations

from itertools import count
from sys import hash_info
from unittest.mock import patch

import candidate


def example(items, fn, step, key=None):
    calls = []

    def seen(x):
        calls.append(x)
        return fn(x)

    with patch.object(candidate, "tick", count(0, step).__next__):
        out, n = candidate.run(seen, items, key)
    assert out == [fn(x) for x in items] and n == len(calls)
    keys = [key(x) for x in items] if key else items
    assert len(set(keys)) <= n <= len(items)
    return n


def main():
    assert example([], abs, 1) == 0
    assert example([1] * 31, abs, 2000) == 31
    assert example([3] * 2048, abs, 1) == 2048
    assert example([3] * 2048, abs, 2000) == 1
    assert example([3] * 2048, abs, 2400) == 1
    assert example([3] * 2048, abs, 790) == 2048
    for n in (32, 33, 120, 127, 256, 500, 1100, 9200):
        rows = [[i % 47, i] for i in range(n)]
        assert example(rows, lambda x: x[0] or None, 1800, lambda x: x[0]) == min(n, 47)
        example(list(range(n)), abs, 2000)
        for step in (0, 10, 420, 1050, 2000):
            example([i % 13 for i in range(n)], lambda x: (x, x*x), step)
    collision = [i * hash_info.modulus for i in range(25)] + [1] * 512
    assert example(collision, abs, 2000) == len(collision)
    bigger = [3] * 25 + [1 << 8000] * 512
    assert example(bigger, int.bit_length, 2000) == 513
    assert example([1 << 32768] * 256, int.bit_length, 2000) == 256
    for step in (0, 2000):
        for exc in (ValueError, StopIteration, LookupError):
            for at in (0, 1, 16, 17, 24, 25, 120, 255, 511):
                seen = []

                def fail(x):
                    seen.append(x)
                    if x == at:
                        raise exc()
                    return x

                with patch.object(candidate, "tick", count(0, step).__next__):
                    try:
                        candidate.run(fail, list(range(512)))
                    except exc:
                        pass
                    else:
                        raise AssertionError("missed error")
                assert seen == list(range(at + 1))
    print("Passed direct, reuse, cost, shape, collision and error paths")


if __name__ == "__main__":
    main()
