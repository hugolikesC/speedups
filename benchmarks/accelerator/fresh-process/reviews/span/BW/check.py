"""Verify the trace, nested windows and block counts without running Rust."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def verify(n):
    result = example(n)
    assert type(result) is tuple and len(result) == 2
    assert result == example(n)
    values, requests = result
    size = 8 * n
    width = min(256, size // 2)
    assert type(values) is tuple and len(values) == size <= 32768
    assert all(type(v) is int and -(2**31) <= v < 2**31 for v in values)
    assert len(set(values)) > 1
    assert type(requests) is tuple and len(requests) == 2 * width <= 1024
    assert len(set(requests)) == len(requests)

    # Compare each incremental answer with a fresh scan of that exact slice.
    state = [(2**31 - 1, -(2**31), 0)] * 2
    visits = 0
    blocks = 0
    for i, request in enumerate(requests):
        assert type(request) is tuple and len(request) == 2
        left, right = request
        assert type(left) is int and type(right) is int and 0 <= left < right <= size
        length, side = i // 2 + 1, i % 2
        assert request == ((0, length) if side == 0 else (size - length, size))
        new = values[right - 1 if side == 0 else left]
        lo, hi, total = state[side]
        state[side] = min(lo, new), max(hi, new), total + new
        part = values[left:right]
        assert state[side] == (min(part), max(part), sum(part))
        visits += right - left
        if right - left >= 32:
            blocks += sum(start % 16 == 0 for start in range(left, right - 15))

    assert visits == width * (width + 1)
    if n == 4096:
        assert blocks == 3840 <= 2 * (size // 16) == 4096
        assert visits == 65792 and len(requests) == 512
        assert visits <= size * 4 + len(requests) * 24
    if n == 127:
        assert blocks > 2 * (size // 16)


if __name__ == "__main__":
    for frames in (1, 4, 127, 4096):
        verify(frames)
    print("OK")
