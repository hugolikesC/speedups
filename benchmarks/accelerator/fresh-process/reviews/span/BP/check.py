"""Check the generated windows and the proposed two-ended update rule."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worst import example


def check(n):
    case = example(n)
    assert type(case) is tuple and len(case) == 2 and case == example(n)
    values, requests = case
    size = len(values)
    assert type(values) is tuple and size == n * 8 <= 32768
    assert all(type(x) is int and -(2**31) <= x < 2**31 for x in values)
    width = min(256, size // 2)
    assert type(requests) is tuple and len(requests) == 2 * width <= 1024
    assert len(set(requests)) == len(requests)

    scans = updates = 0
    state = [(2**31 - 1, -(2**31), 0)] * 2
    for j, query in enumerate(requests):
        assert type(query) is tuple and len(query) == 2
        left, right = query
        assert type(left) is int and type(right) is int
        assert 0 <= left < right <= size
        step, side = divmod(j, 2)
        assert right - left == step + 1
        assert (left == 0 if side == 0 else right == size)

        scans += right - left
        x = values[right - 1 if side == 0 else left]
        lo, hi, total = state[side]
        state[side] = (min(lo, x), max(hi, x), total + x)
        updates += 1
        window = values[left:right]
        assert state[side] == (min(window), max(window), sum(window))

    assert scans == width * (width + 1) and updates == 2 * width
    if n == 4096:
        assert size == 32768 and width == 256
        assert scans == 65792 and updates == 512
        assert scans < len(requests) * size
        assert scans <= 3 * size
        assert len(set(requests[:128])) == 128
        assert scans <= 4 * size + 24 * len(requests)


if __name__ == "__main__":
    for seconds in (1, 4, 127, 4096):
        check(seconds)
    print("All four recordings passed the paired-window checks.")
