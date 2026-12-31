"""Check the family without importing a solver."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases

MIN = -2147483648
MAX = 2147483647


def reference(rows, request):
    left, right, lo, hi = request
    count = total = 0
    for key, weight in rows[left:right]:
        if lo <= key < hi:
            count += 1
            total += weight
    return count, total


def validate(triples):
    assert len(triples) == 12
    names = set()
    large = 0
    for triple in triples:
        assert type(triple) is tuple and len(triple) == 3
        name, rows, requests = triple
        assert type(name) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", name)
        assert name not in names
        names.add(name)
        assert type(rows) is tuple and 1 <= len(rows) <= 4096
        assert type(requests) is tuple and 1 <= len(requests) <= 240
        if len(rows) >= 3000 and len(requests) == 240:
            large += 1
        for row in rows:
            assert type(row) is tuple and len(row) == 2
            assert all(type(x) is int and MIN <= x <= MAX for x in row)
        for req in requests:
            assert type(req) is tuple and len(req) == 4
            assert all(type(x) is int for x in req)
            l, r, lo, hi = req
            assert 0 <= l <= r <= len(rows)
            assert MIN <= lo <= MAX and MIN <= hi <= MAX
            if l == r or lo >= hi:
                assert reference(rows, req) == (0, 0)
    assert large >= 2


def main():
    batch = tuple(cases())
    validate(batch)
    assert batch == tuple(cases())
    inputs = {label: (rows, requests) for label, rows, requests in batch}

    def answers(name, indexes=None):
        rows, requests = inputs[name]
        if indexes is None:
            indexes = range(len(requests))
        return tuple(reference(rows, requests[i]) for i in indexes)

    empty = (0, 0)
    assert answers("low-single") == ((1, MIN), (1, MIN), empty, empty, empty, empty)
    assert answers("high-exclusion") == ((1, MAX), empty, empty, empty, (1, MAX))
    carry = (2, 2147483648)
    assert answers("positive-carry") == (carry, carry, (3, MAX), (1, 1), empty, carry)
    assert answers("negative-borrow") == (
        (2, -2147483649), (3, MIN), (2, 0), (1, 1), empty
    )
    assert answers("zero-with-hits") == (
        (6, 0), (3, 0), (3, 0), empty, empty, empty, carry
    )
    # The weight-zero row at key zero still contributes to each count.
    assert answers("signed-thresholds", (8, 41)) == ((17, -8), (3, 2 * MIN))
    assert answers("run-cancellation", (0, 1, 2)) == (
        (33, 33 * MAX), (33, 33 * MIN), (66, -33)
    )
    assert answers("prefix-difference") == (
        (2, 1), empty, (127, 127 * MIN), (3, MIN + 1), (3, MIN + 1),
        (130, 128 * MIN + 1)
    )

    # Partition by key. A reversed band contributes no rows.
    groups = answers("alternating-sign")
    for i in range(0, len(groups), 4):
        both, negative, positive, reversed_band = groups[i:i + 4]
        assert both == (negative[0] + positive[0], negative[1] + positive[1])
        assert reversed_band == empty
        assert negative[1] > MAX and positive[1] < MIN

    assert answers("negative-limit", (0, 239)) == (
        (4096, -(2 ** 43)), (3618, 3618 * MIN)
    )
    ((count, total),) = answers("positive-fringe", (0,))
    assert count == 3854 and count * (MAX - 40) <= total <= count * MAX

    # Partition by position. Each selected left row has one opposite partner.
    for i in (0, 1, 15, 16, 63, 79):
        whole, left, right = answers("mirrored-halves", range(3 * i, 3 * i + 3))
        assert left[1] > 2 ** 32
        assert right == (left[0], -left[1])
        assert whole == (2 * left[0], 0)
    print("Passed 12 deterministic cases, shape checks and reference invariants.")


if __name__ == "__main__":
    main()
