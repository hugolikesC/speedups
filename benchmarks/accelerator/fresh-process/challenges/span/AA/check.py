"""Check the generator contract and illustrate the collisions."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(values, request):
    l, r = request
    span = values[l:r]
    if not span:
        return None, None, 0
    return min(span), max(span), sum(span)


def validate(batch):
    assert len(batch) == 12
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        name, values, requests = case
        assert type(name) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", name)
        assert type(values) is tuple and 0 < len(values) <= 4096
        assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in values)
        assert type(requests) is tuple and 2 <= len(requests) <= 240
        n = len(values)
        for request in requests:
            assert type(request) is tuple and len(request) == 2
            l, r = request
            assert type(l) is int and type(r) is int and 0 <= l <= r <= n
        assert (0, 0) in requests and (n, n) in requests and (0, n) in requests
        assert values.count(min(values)) >= 2 and values.count(max(values)) >= 2

        first, second = requests[:2]
        assert first[1] - first[0] == second[1] - second[0] > 0
        a, b = reference(values, first), reference(values, second)
        assert a[2] == b[2] and a[:2] != b[:2], name
        if n <= 19:
            assert len(set(requests)) == (n + 1) * (n + 2) // 2
        else:
            assert requests[-1] == first
            assert (len(requests) - 12) % 4 == 0
            for i in range(11, len(requests) - 1, 4):
                left, right = requests[i:i + 2]
                assert left[1] - left[0] == right[1] - right[0]
                assert reference(values, left)[2] == reference(values, right)[2]
    assert len({name for name, _, _ in batch}) == 12
    assert sum(len(v) >= 4000 and len(q) == 240 for _, v, q in batch) >= 2


def main():
    first, second = tuple(cases()), tuple(cases())
    validate(first)
    validate(second)
    assert first == second
    data = {name: values for name, values, _ in first}

    tiny = data["zero_pair"]
    assert tuple(reference(tiny, q) for q in ((0, 2), (2, 4), (4, 6), (6, 6))) == (
        (-1, 1, 0), (0, 0, 0), (-1, 1, 0), (None, None, 0)
    )
    parents = data["equal_parents"]
    assert reference(parents, (0, 8)) == reference(parents, (8, 16)) == (-8, 8, 0)
    assert reference(parents, (2, 6)) == (-8, 8, 0)
    assert reference(parents, (10, 14)) == (0, 0, 0)

    high = data["fixed_high"]
    low = data["fixed_low"]
    assert reference(high, (0, 3)) == (-2147483648, 2147483647, -1)
    assert reference(high, (3, 6)) == (-2147483647, 2147483647, -1)
    assert reference(low, (0, 3)) == (-2147483648, 2147483647, -2)
    assert reference(low, (3, 6)) == (-2147483648, 2147483646, -2)

    slide = data["sliding_ties"]
    assert reference(slide, (2, 19)) == (-9, 9, 0)
    assert reference(slide, (3, 19)) == (-3, 9, 9)
    assert reference(slide, (4, 19)) == (-3, 3, 0)
    wide = data["wide_totals"]
    assert reference(wide, (0, 4)) == (2147483643, 2147483647, 8589934580)
    assert reference(wide, (8, 12)) == (-2147483648, -2147483644, -8589934584)

    for label, center, radius in (
        ("near_min", -(1 << 31) + 127, 127),
        ("near_max", (1 << 31) - 1 - 64, 64),
    ):
        values = data[label]
        n = len(values)
        assert reference(values, (0, n)) == (center - radius, center + radius, n * center)
        assert abs(n * center) > 1 << 31
    print("All 12 stress cases passed shape, repeatability and answer checks.")


if __name__ == "__main__":
    main()
