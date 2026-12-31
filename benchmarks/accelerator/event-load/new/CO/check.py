"""Check shelter demand against an independent minute-by-minute count."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert data == generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    end, ledger = data
    assert type(end) is int and end == horizon
    assert type(ledger) is tuple and len(ledger) == n
    for entry in ledger:
        assert type(entry) is tuple and len(entry) == 3
        assert all(type(value) is int for value in entry)
        a, b, seats = entry
        assert 0 <= a <= b <= end
        assert a < b or end == 0
        assert 1 <= abs(seats) <= 8
    return data


def literal(end, ledger):
    durations = {}
    for minute in range(end):
        level = sum(seats for a, b, seats in ledger if a <= minute < b)
        durations[level] = durations.get(level, 0) + 1
    return tuple(sorted(durations.items()))


def tiny():
    cases = 0
    for seed in (-7, 0, 1, 6, 85, 2**61 + 57):
        for end in (0, 1, 3, 5, 11, 30, 50, 123, 241):
            for n in (0, 1, 2, 7, 19, 37, 90):
                data = checked(seed, n, end)
                result = direct(*data)
                assert type(result) is tuple
                for pair in result:
                    assert type(pair) is tuple and len(pair) == 2
                    assert all(type(field) is int for field in pair)
                    assert pair[0] >= 0 and pair[1] > 0
                assert result == literal(*data)
                assert sum(width for _, width in result) == end
                booked = sum((b - a) * seats for a, b, seats in data[1])
                assert sum(level * width for level, width in result) == booked
                cases += 1
    assert cases == 378


def examples():
    # At minute six four seats are released and two stay until minute eight.
    # Demand over the twelve minutes is 0,4,4,7,9,9,5,5,3,3,0,0.
    ledger = ((1, 9, 4), (3, 10, 3), (4, 6, 2), (6, 9, -4), (6, 8, 2))
    assert direct(12, ledger) == ((0, 3), (3, 2), (4, 2), (5, 2), (7, 1), (9, 2))
    assert direct(0, ((0, 0, 8),)) == ()
    assert direct(5, ((2, 5, -7), (2, 5, 7), (1, 1, 1))) == ((0, 5),)
    assert direct(4, ((0, 4, -2), (1, 3, 3))) == ((-2, 2), (1, 2))


def long_inputs_only():
    for horizon in (10**12 + 3, 10**15):
        checked(0, 0, horizon)
        _, ledger = checked(20, 381, horizon)
        assert ledger != checked(21, 381, horizon)[1]
        assert max(b for _, b, _ in ledger) > horizon // 2
        assert any(seats < 0 for _, _, seats in ledger)
        assert len({a for a, _, _ in ledger}) > 10
        assert all(b - a <= 80 for a, b, _ in ledger)


if __name__ == "__main__":
    tiny()
    examples()
    long_inputs_only()
