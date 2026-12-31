"""Validate the generated masks and horizontal searches."""

import sys
from math import isqrt
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    data, requests = result
    assert type(data) is bytes and len(data) == n
    assert type(requests) is tuple and len(requests) == q
    assert generate(seed, n, q) == result
    assert generate(seed, n, q // 2) == (data, requests[:q // 2])

    width = isqrt(n * Random(seed).choice((1, 2, 3)))
    previous = None
    lengths = set()
    adjacent = sampled = 0
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        l, r, word = request
        assert type(l) is int and type(r) is int and 0 <= l < r <= n
        assert l // width == (r - 1) // width
        assert type(word) is bytes and 1 <= len(word) <= 64
        assert len(word) <= r - l or r == n
        lengths.add(len(word))

        # A new nonuniform probe must be a sample from its first scanline.
        if previous and previous[0] + width == l and previous[2] == word:
            adjacent += 1
        elif word != bytes(len(word)) and word != b"\xff" * len(word):
            assert word in data[l:r]
            sampled += 1
        previous = request

    if n == 1:
        assert data == b"\xff"
    if n >= 127 and q >= 30:
        assert len(lengths) > 1 and adjacent
    if n >= 3000 and q >= 700:
        assert 0 in data and 255 in data and any(0 < value < 255 for value in data)
        assert sampled
    return data


def main():
    for n, q in ((1, 0), (1, 4), (2, 7), (127, 30), (3000, 700), (8191, 240)):
        masks = tuple(check(seed, n, q) for seed in (0, 17, 924))
        if n >= 127:
            assert len(set(masks)) == len(masks)

    for n, q in ((0, 1), (1, -1)):
        try:
            generate(0, n, q)
        except ValueError:
            continue
        raise AssertionError("Invalid dimensions were accepted")
    print("Mask and request checks passed.")


if __name__ == "__main__":
    main()
