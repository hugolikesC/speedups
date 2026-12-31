"""Verify the combs from their links alone, without coordinate formulas."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(nxt, cost, x, left):
    # Record the budget and counter on first arrival at each state.
    first = {}
    total = 0
    while left and x not in first:
        first[x] = left, total
        total += cost[x]
        x = nxt[x]
        left -= 1
    if left:
        previous, saved = first[x]
        period = previous - left
        assert 1 <= period <= len(nxt)
        turns, residue = divmod(left, period)
        total += turns * (total - saved)
        for _ in range(residue):
            total += cost[x]
            x = nxt[x]
    return x, total


def check_record(record):
    assert type(record) is tuple and len(record) == 5
    label, nxt, cost, queries, expected = record
    assert type(label) is str and 0 < len(label) <= 40
    assert label.isascii() and label.isprintable()
    assert all(type(t) is tuple for t in (nxt, cost, queries, expected))
    n = len(nxt)
    assert 1 <= n <= 6000 and len(cost) == n
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert all(type(w) is int and -1000000 <= w <= 1000000 for w in cost)
    indegree = [0] * n
    for v in nxt:
        indegree[v] += 1
    assert sum(count > 1 for count in indegree) >= 3
    assert 1 <= len(queries) <= 64 and len(expected) == len(queries)
    for i, (query, answer) in enumerate(zip(queries, expected)):
        for pair in (query, answer):
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(v) is int for v in pair) and 0 <= pair[0] < n
        assert 0 <= query[1] <= 10**15
        actual = reference(nxt, cost, *query)
        assert answer == actual, (label, i, query, answer, actual)


def main():
    records = tuple(cases())
    assert len(records) == 8
    for record in records:
        check_record(record)
    by_name = {row[0]: row for row in records}
    assert len(by_name) == 8
    assert len({(row[1], row[2], row[3]) for row in records}) == 8
    assert any(len(set(row[3])) < len(row[3]) for row in records)
    assert any(k == 10**15 for row in records for _, k in row[3])
    totals = [total for row in records for _, total in row[4]]
    assert min(totals) < -(1 << 63) and max(totals) >= 1 << 63

    # Verify boundary charges independently of the repeat detector.
    short = by_name["five short walks"]
    assert sum(k for _, k in short[3]) == 5
    _, _, _, q, answers = by_name["three boundaries"]
    at = {k: answer for (x, k), answer in zip(q, answers) if x == q[0][0]}
    assert at[7][1] - at[6][1] == -21596
    assert at[18][1] - at[17][1] == -97
    assert at[17][0] == at[22][0] and at[22][1] - at[17][1] == 93
    equal = by_name["equal depth tips"][4]
    assert len({x for x, _ in equal[0::4]}) > 1
    assert len({x for x, _ in equal[1::4]}) == 1
    assert len({w for _, w in equal[2::4]}) == 16
    sweep = by_name["spine discovered inside out"][4]
    assert len({x for x, _ in sweep[28:53]}) == 1
    laps = by_name["zero cost laps"][4]
    assert laps[3] == laps[5] == laps[7]
    assert laps[4] == laps[6] and laps[4][1] - laps[3][1] == -1000000
    held = by_name["deep tooth and negative hold"][4]
    assert held[-1][1] == -(10**21)


if __name__ == "__main__":
    main()
