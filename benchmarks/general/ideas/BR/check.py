"""Small exhaustive probes of answer order, coverage and the admission test."""

from itertools import combinations_with_replacement

from experiment import choose, coalesced, direct, queued, repeated


def check(cuts, width):
    intervals = list(zip(cuts, cuts[width:]))
    q = len(intervals)
    values = (2, -7, 4, 3)
    expected = [sum(values[left:right]) for left, right in intervals]
    visited = []

    def score(data, left, right):
        visited.append((left, right))
        return sum(data[left:right])

    assert coalesced(score, values, cuts, width) == expected
    active = (cuts if width <= q else cuts[:q] + cuts[width:])
    assert visited == list(zip(active, active[1:]))
    assert direct(score, values, cuts, width) == expected
    assert visited[-q:] == intervals

    excess = sum(b - a for a, b in intervals) - (cuts[-1] - cuts[0])
    for budget in (0, 1, excess // q, None):
        method = choose(cuts, width, budget)
        if method is coalesced:
            assert excess > budget * q
        if method is repeated:
            assert len(set(intervals)) == 1
        if budget is None:
            assert method is direct
        assert queued(score, values, cuts, width, budget) == expected


def main():
    cases = 0
    for size in range(2, 9):
        for cuts in combinations_with_replacement(range(5), size):
            for width in range(1, size):
                check(cuts, width)
                cases += 1

    # Nonzero origins and large gaps on a regular grid.
    data = b"abbac" * 4000
    for step in (1, 260, 261):
        cuts = range(3, 4 + step * 64, step)
        for w in range(1, 65):
            expected = [data[i:j].count(b"a") for i, j in zip(cuts, cuts[w:])]
            assert queued(data.count, b"a", cuts, w, 256) == expected
            saved = (w - 1) * (64 - w) * step
            assert (choose(cuts, w, 256) is coalesced) == (saved > len(expected) * 256)
    # A two-byte marker can straddle a cut. Only the direct route is valid.
    assert queued(b"aaa".count, b"aa", range(4), 2, None) == [1, 1]
    assert coalesced(b"aaa".count, b"aa", range(4), 2) == [0, 0]
    print("Passed", cases, "irregular and 192 regular queues plus a nonadditive counterexample")


if __name__ == "__main__":
    main()
