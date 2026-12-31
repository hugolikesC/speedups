"""Verify the timetable, vessel assignments and exact daily balances."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert type(queries) is tuple and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    # Distinct vessels can never be sent to the same next duty.
    assert len(set(nxt)) == n
    assert all(type(v) is int and -28800 <= v <= 14400 for v in cost)
    assert all((v + 28800) % 120 == 0 for v in cost)
    if queries:
        assert queries[0][1] == horizon
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, days = pair
        assert type(start) is int and 0 <= start < n
        assert type(days) is int and horizon // 2 <= days <= horizon


def unchanged(a, b):
    assert a[:2] == b[:2]
    assert tuple(x for x, _ in a[2]) == tuple(x for x, _ in b[2])


def replay(nxt, cost, queries):
    # Accumulate actual sailing minutes and deduct the allowance once.
    expected = []
    for start, days in queries:
        assert days <= 300
        slot, minutes, elapsed = start, 0, 0
        while elapsed < days:
            minutes += (cost[slot] + 28800) // 60
            slot = nxt[slot]
            elapsed += 1
        expected.append((slot, 60 * (minutes - 480 * days)))
    return tuple(expected)


def hand_worked():
    # Two daily slots. Vessels exchange assignments at the end of day two.
    # The four days from slot 0 run for 440, 480, 540 and 360 minutes.
    # This is 100 minutes under budget. Two more days save another 40.
    nxt = (2, 3, 1, 0)
    cost = (-2400, 3600, 0, -7200)
    queries = ((0, 6), (2, 3), (1, 4), (3, 5), (2, 3))
    expected = ((1, -8400), (0, -3600), (1, -6000), (0, -13200), (0, -3600))
    assert direct(nxt, cost, queries) == expected
    assert direct(nxt, cost, ((3, 0), (0, 1))) == ((3, 0), (2, -2400))
    assert direct(nxt, cost, ()) == ()


def main():
    hand_worked()
    checked = 0
    for seed in (-11, 0, 1, 2, 839, 27191):
        for n in (1, 2, 7, 13, 14, 15, 28, 65, 173, 401):
            for m, horizon in ((0, 13), (1, 0), (7, 1), (13, 8), (15, 45), (12, 237)):
                data = generate(seed, n, m, horizon)
                schema(data, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                other = generate(seed, n, m, horizon + 19)
                schema(other, n, m, horizon + 19)
                unchanged(data, other)
                answers = direct(*data)
                assert type(answers) is tuple and len(answers) == m
                for pair in answers:
                    assert type(pair) is tuple and len(pair) == 2
                    assert all(type(v) is int for v in pair)
                assert answers == replay(*data)
                checked += 1

            # A permutation preserves the whole roster's total each day.
            nxt, cost, _ = data
            everyone = direct(nxt, cost, tuple((i, 9) for i in range(n)))
            assert len({slot for slot, _ in everyone}) == n
            assert sum(v for _, v in everyone) == 9 * sum(cost)

    # Generation only at the maximum horizon.
    large = []
    for seed in (3, 41):
        data = generate(seed, 1301, 148, 10**15)
        schema(data, 1301, 148, 10**15)
        assert data == generate(seed, 1301, 148, 10**15)
        unchanged(data, generate(seed, 1301, 148, 0))
        assert min(data[1]) < 0 < max(data[1])
        assert len({t for _, t in data[2]}) > 1
        large.append(data)
    a, b = large
    assert a[0] != b[0] and a[1] != b[1]
    assert tuple(s for s, _ in a[2]) != tuple(s for s, _ in b[2])
    print("Verified", checked, "small inputs and two maximum-horizon generations.")


if __name__ == "__main__":
    main()
