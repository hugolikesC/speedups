"""Additional finite checks of interval proofs and pause behavior."""

from collections import Counter
from itertools import product

from experiment import (
    Brackets, graph_data, item_data, pack, reachable, slack, utility,
    vertex_count, word_data, wrap,
)


def check_intervals(solve, data, tag, limits):
    seen, answers, c = {}, [], Counter()
    for x in limits:
        answer = solve(data, x, c)
        answers.append(answer)
        t = tag(answer, c)
        if t is not None:
            first = seen.setdefault(t, len(answers) - 1)
            assert all(a == answer for a in answers[first:])


def check_tags():
    for factory in (graph_data, word_data, item_data):
        assert len({factory(i) for i in range(66)}) == 66
    for f in (0, 1, 17, 65):
        check_intervals(reachable, graph_data(f), vertex_count, range(151))
        check_intervals(wrap, word_data(f), slack, range(1, 281))
        check_intervals(pack, item_data(f), utility, range(171))
    for widths in product((1, 2, 3), repeat=5):
        check_intervals(wrap, widths, slack, range(1, 16))

    c = Counter()
    a, b = (wrap((2,) * 4, x, c) for x in (4, 6))
    assert len(a) == len(b) and a != b and slack(a, c) != slack(b, c)
    assert slack(wrap((1,) * 17, 1, c), c) is None
    items = ((1, 5), (2, 5), (1, 5))
    assert pack(items, 1, c) == (5, 2)
    assert pack(items[:2], 2, c) == (5, 0)


def check_gate():
    def solve(f, x, c):
        return (f, x // 8)

    def tag(answer, c):
        return answer[1]

    for length in range(97):
        counts = Counter()
        engine = Brackets(solve, tag, counts)
        for i in range(length):
            assert engine.apply(i, 0) == (i, 0)
        assert counts["tags"] == 4 * (length // 32) + min(4, length % 32)
        for _ in range(30):
            assert engine.apply(200, 3) == (200, 0)
        assert counts["hits"] >= 1

    counts = Counter()
    engine = Brackets(solve, tag, counts)
    for x in (8, 15, 9):
        assert engine.apply(0, x) == (0, 1)
    for i in range(1, 5):
        assert engine.apply(i, 9) == (i, 1)
    assert engine.wait == 28
    assert engine.apply(0, 12) == (0, 1)
    assert counts["hits"] == 2 and engine.wait == 0


if __name__ == "__main__":
    check_tags()
    check_gate()
    print("interval and gate checks passed")
