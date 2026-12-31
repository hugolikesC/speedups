"""Check booking semantics on tiny calendars and generation on long ones."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked_input(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    assert data == generate(seed, n, horizon)
    size, ledger = data
    assert type(size) is int and size == horizon
    assert type(ledger) is tuple and len(ledger) == n
    for row in ledger:
        assert type(row) is tuple and len(row) == 3
        start, stop, desks = row
        assert all(type(v) is int for v in row)
        assert 0 <= start <= stop <= horizon
        assert -1000000 <= desks <= 1000000 and desks != 0
        assert not horizon or start < stop
    return data


def reference(horizon, ledger):
    counts = {}
    for slot in range(horizon):
        occupied = sum(d for a, b, d in ledger if a <= slot < b)
        counts[occupied] = counts.get(occupied, 0) + 1
    return tuple(sorted(counts.items()))


def hand_cases():
    # Four core desks, two visitors, a partial release and a late arrival.
    ledger = ((1, 8, 4), (3, 6, 2), (5, 8, -1), (6, 9, 1))
    assert direct(10, ledger) == ((0, 2), (1, 1), (4, 4), (5, 1), (6, 2))
    # The general input contract also permits a negative net level.
    assert direct(5, ((2, 5, -3), (0, 2, 2), (2, 2, 100))) == ((-3, 3), (2, 2))
    assert direct(4, ((0, 4, 7), (0, 4, -7))) == ((0, 4),)
    assert direct(0, ((0, 0, 1),)) == ()


def small():
    cases = 0
    for seed in (-44, 0, 1, 17, 91, 2**63 + 4):
        for n in (0, 1, 2, 5, 11, 29, 48):
            for horizon in (0, 1, 2, 13, 31, 32, 33, 96, 159, 165, 349):
                data = checked_input(seed, n, horizon)
                result = direct(*data)
                assert type(result) is tuple
                for pair in result:
                    assert type(pair) is tuple and len(pair) == 2
                    assert all(type(x) is int for x in pair)
                    assert pair[0] >= 0 and pair[1] > 0
                assert result == reference(*data)
                assert sum(width for _, width in result) == horizon
                desk_slots = sum((b - a) * load for a, b, load in data[1])
                assert sum(load * width for load, width in result) == desk_slots
                cases += 1
    assert cases == 462


def large_generation_only():
    for horizon in (10**15 - 1, 10**15):
        checked_input(5, 0, horizon)
        _, ledger = checked_input(7, 303, horizon)
        assert ledger != checked_input(8, 303, horizon)[1]
        assert any(load < 0 for _, _, load in ledger)
        assert max(b for _, b, _ in ledger) > 2**48
        assert len({a // 160 for a, _, _ in ledger}) > 10
        assert all(b - a <= 160 for a, b, _ in ledger)


if __name__ == "__main__":
    hand_cases()
    small()
    large_generation_only()
