"""Validate each response in input order with an independent cycle detector."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def walk(nxt, cost, state, left):
    seen = {}
    total = 0
    while left and state not in seen:
        seen[state] = left, total
        total += cost[state]
        state = nxt[state]
        left -= 1
    if left:
        earlier, amount = seen[state]
        turns, extra = divmod(left, earlier - left)
        total += turns * (total - amount)
        for _ in range(extra):
            total += cost[state]
            state = nxt[state]
    return state, total


def pair(row):
    return type(row) is tuple and len(row) == 2 and all(type(x) is int for x in row)


def check():
    examples = tuple(cases())
    assert len(examples) == 8 and examples == tuple(cases())
    labels = set()
    max_steps = 10**15
    has_empty = has_cheap = has_late = has_negative = has_positive = False
    for case in examples:
        assert type(case) is tuple and len(case) == 5
        label, nxt, cost, queries, answers = case
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 0 < len(label) <= 24 and label not in labels
        labels.add(label)
        assert all(type(x) is tuple for x in (nxt, cost, queries, answers))
        n = len(nxt)
        assert 1 <= n <= 6000 and len(cost) == n
        assert all(type(x) is int and 0 <= x < n for x in nxt)
        assert all(type(x) is int and abs(x) <= 1000000 for x in cost)
        assert len(queries) == len(answers) <= 64
        modes = set()
        for i, (query, answer) in enumerate(zip(queries, answers)):
            assert pair(query) and pair(answer)
            start, steps = query
            assert 0 <= start < n and 0 <= steps <= max_steps
            assert 0 <= answer[0] < n
            assert answer == walk(nxt, cost, start, steps), (label, i, query, answer)
            if steps == 0:
                assert answer == (start, 0)
            if steps == 1:
                assert answer == (nxt[start], cost[start])
            modes.add(steps)
            has_negative |= answer[1] < -(2**63)
            has_positive |= answer[1] >= 2**63
        if queries:
            assert {0, 1} <= modes
            has_cheap |= modes == {0, 1} and n > 1000
            has_late |= (queries[-1][1] == max_steps and len(queries) == 64
                         and all(k < 2 for _, k in queries[:-1]))
        else:
            has_empty = True
    assert has_empty and has_cheap and has_late and has_negative and has_positive


if __name__ == "__main__":
    check()
