"""Check exact orders, per-step bounds and fresh four-call scripts."""

from itertools import product

from experiment import MODES, Probe, direct, examples, measure


class Field:
    def __init__(self, index, ok, size):
        self.index, self.ok, self.size = index, ok, size

    def __len__(self):
        return self.size


def prefix(order, fields):
    for k, i in enumerate(order):
        if not fields[i].ok:
            return order[:k + 1]
    return order


def transitions():
    """Materialize the specification independently of the circular search."""
    tested = 0
    possibilities = tuple(product((False, True), (0, 1, 9)))
    for n in range(5):
        for choices in product(possibilities, repeat=n):
            fields = tuple(Field(i, *spec) for i, spec in enumerate(choices))
            expected = all(x.ok for x in fields)
            visits = []

            def test(field):
                visits.append(field.index)
                return field.ok

            for start in range(n or 1):
                order = list(range(start, n)) + list(range(start))
                usual = prefix(order, fields)
                visits.clear()
                assert direct(fields, test, start) is expected and visits == usual
                for d, limit in product(range(-2, n + 2), (False, True)):
                    plan = Probe(limit)
                    plan.rank = d
                    perm = order.copy()
                    decline = False
                    if 0 < d < n:
                        decline = limit and len(fields[order[d]]) > len(fields[start])
                        if not decline:
                            perm.insert(0, perm.pop(d))
                    visits.clear()
                    assert plan(fields, test, start) is expected
                    assert visits == prefix(perm, fields)
                    assert len(visits) <= len(usual) + 1
                    paid = len(visits) > len(usual)
                    if d < 0 or decline or paid:
                        assert plan.rank == (d if d < 0 else -2 if decline else -1)
                    else:
                        assert plan.rank == (0 if expected else order.index(visits[-1]))
                    if limit:
                        anchor_units = sum(len(fields[i]) for i in usual)
                        allowed = len(fields[start]) if paid else 0
                        assert sum(len(fields[i]) for i in visits) <= anchor_units + allowed
                    tested += 1
    print(tested, "state transitions passed")


def cohorts(n, starts, paths):
    # Every field in a script has a distinct ID independent of the hidden path.
    requests = tuple((h, tuple((j * n + i,) for i in range(n))) for j, h in enumerate(starts))
    totals = dict.fromkeys(MODES, 0)
    wins = ties = losses = 0
    for path in paths:
        # Rank n represents all passing. Only the predicate uses this set.
        bad = {row[(h + d) % n] for (h, row), d in zip(requests, path) if d != n}

        def valid(field):
            return field not in bad

        wanted = tuple(d == n for d in path)
        counts = {}
        for mode in MODES:
            result, calls, _, _ = measure(mode, valid, requests)
            assert result == wanted
            totals[mode] += calls
            counts[mode] = calls
        diff = counts["probe"] - counts["anchor"]
        assert diff <= 1
        wins += diff < 0
        ties += diff == 0
        losses += diff > 0
    print(wins + ties + losses, "four-call scripts", totals)
    print("probe vs anchor, wins ties losses", wins, ties, losses)
    return totals


def main():
    transitions()
    for _, valid, requests in examples():
        expected = tuple(all(map(valid, fields)) for _, fields in requests)
        for mode in MODES:
            assert measure(mode, valid, requests)[0] == expected

    n = 32
    stable = cohorts(n, (5, 21, 2, 12), ((r,) * 4 for r in range(n)))
    assert stable["anchor"] == stable["quarter"] == 4 * n * (n + 1) // 2
    assert stable["probe"] == n * (n + 1) // 2 + 3 * n

    n = 8
    independent = cohorts(n, (1, 6, 2, 4), product(range(n + 1), repeat=4))
    expected = 4 * (n * (n + 1) // 2 + n) * (n + 1) ** 3
    assert set(independent.values()) == {expected}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable the checks")
    main()
