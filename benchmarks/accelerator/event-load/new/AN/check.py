"""Validate the quay ledger and independently count short reports."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked_ledger(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    assert data == generate(seed, n, horizon)
    limit, events = data
    assert type(limit) is int and limit == horizon
    assert type(events) is tuple and len(events) == n
    for record in events:
        assert type(record) is tuple and len(record) == 3
        a, b, change = record
        assert type(a) is type(b) is type(change) is int
        assert 0 <= a <= b <= horizon
        assert -1_000_000 <= change <= 1_000_000
    return events


def compare(horizon, events):
    expected = {}
    for tick in range(horizon):
        free = sum(value for start, end, value in events if start <= tick < end)
        expected[free] = expected.get(free, 0) + 1
    result = direct(horizon, events)
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        level, duration = pair
        assert type(level) is type(duration) is int and duration > 0
    assert result == tuple(sorted(expected.items()))
    assert result == direct(horizon, events[::-1])
    assert sum(duration for _, duration in result) == horizon
    assert sum(v * t for v, t in result) == sum((b - a) * v for a, b, v in events)


def hand_worked():
    # The loan lasts from tick 1 to tick 9. At 6 a 110 dm booking
    # ends and a 125 dm boat arrives. The 80 dm booking cancels.
    events = (
        (4, 9, -90), (1, 9, 300), (2, 6, -110), (6, 10, -125),
        (5, 8, -80), (5, 8, 80), (10, 10, -100),
    )
    expected = ((-125, 1), (0, 3), (85, 3), (100, 2), (190, 2), (300, 1))
    assert direct(12, events) == expected
    compare(12, events)
    compare(8, ((0, 8, -90), (4, 8, 300), (0, 4, 90)))
    compare(0, ((0, 0, 40),))


def main():
    hand_worked()
    for seed in (-91, 0, 1, 17, 89, 2**70 + 5):
        for n in (0, 1, 2, 6, 15, 16, 17, 31, 44, 70):
            minutes = 1440 * max(1, (n + 15) // 16)
            native = checked_ledger(seed, n, minutes)
            for h in (0, 1, 3, 16, 37, 61, 121, 10**15 - 1, 10**15):
                events = checked_ledger(seed, n, h)
                assert events == tuple(
                    (a * h // minutes, b * h // minutes, v)
                    for a, b, v in native
                )
                if h <= 121:
                    compare(h, events)

    h = 10**15
    ledger = checked_ledger(73, 251, h)
    assert ledger != checked_ledger(74, 251, h)
    changes = {v for _, _, v in ledger}
    assert min(changes) < 0 < max(changes) and len(changes) > 10
    assert any(a < c < b for a, b, _ in ledger for c, _, _ in ledger)
    assert any(b < c for _, b, _ in ledger for c, _, _ in ledger)


if __name__ == "__main__":
    main()
