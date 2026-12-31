"""Check the generator contract and illustrate the half-open answers."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stress


LOW, HIGH = -(2**31), 2**31 - 1


def reference(rows, request):
    left, right, low, high = request
    count = total = 0
    for i in range(left, right):
        key, weight = rows[i]
        if low <= key < high:
            count += 1
            total += weight
    return count, total


def check_shape(case):
    assert type(case) is tuple and len(case) == 3
    label, rows, requests = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
    assert type(rows) is tuple and len(rows) <= 4096
    assert type(requests) is tuple and len(requests) <= 240
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int and LOW <= x <= HIGH for x in row)
    for request in requests:
        assert type(request) is tuple and len(request) == 4
        assert all(type(x) is int for x in request)
        left, right, low, high = request
        assert 0 <= left <= right <= len(rows)
        assert LOW <= low <= HIGH and LOW <= high <= HIGH


def check_partitions(rows, requests):
    n = len(rows)
    assert n % 2 == 1 and rows[-1] == (0, LOW)
    keys = {key for key, _ in rows[:-1]}
    assert {LOW, HIGH} <= keys and not keys.intersection((-1, 0, 1))
    assert len(keys) & (len(keys) - 1) == 0
    assert tuple(reference(rows, q) for q in requests[1:8]) == (
        (1, LOW), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (1, LOW)
    )
    rounds, remainder = divmod(len(requests) - 10, 5)
    assert rounds > 0 and remainder == 0
    for j in range(rounds):
        start = 10 + 5 * j
        group = requests[start:start + 5]
        (left, right, low, high), suffix, prefix, upper, lower = group
        seam, cut = suffix[0], upper[2]
        assert left < seam <= right and low < cut < high
        assert suffix == (seam, right, low, high)
        assert prefix == (left, seam, low, high)
        assert upper == (left, right, cut, high)
        assert lower == (left, right, low, cut)
        if j in (0, rounds // 2, rounds - 1):
            whole, a, b, c, d = (reference(rows, q) for q in group)
            for k in (0, 1):
                assert whole[k] == a[k] + b[k] == c[k] + d[k]


def main():
    batches = tuple(stress.cases())
    assert len(batches) == 12 and batches == tuple(stress.cases())
    for case in batches:
        check_shape(case)
    assert len({label for label, _, _ in batches}) == 12
    assert sum(1 for _, rows, qs in batches if len(rows) > 3900 and len(qs) > 230) >= 2
    examples = {
        "vacant": ((0, 0), (0, 0)),
        "ceiling": ((0, 0), (0, 0), (0, 0)),
        "last_key": (
            (2, 4294967294), (1, HIGH), (1, HIGH), (1, HIGH), (0, 0), (0, 0)
        ),
        "split_tie": (
            (3, -4294967296), (2, -4294967296), (1, LOW), (2, 4294967294),
            (0, 0), (0, 0), (3, -4294967296)
        ),
    }
    assert examples.keys() <= {label for label, _, _ in batches}
    for label, rows, requests in batches:
        if label in examples:
            assert tuple(reference(rows, q) for q in requests) == examples[label]
        else:
            check_partitions(rows, requests)
    print("12 deterministic cases passed shape, example and partition checks")


if __name__ == "__main__":
    main()
