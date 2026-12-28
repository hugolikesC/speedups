"""Run python3 -B check.py in this directory."""

from workload import cases, project, special


def naive(rows, requests):
    answers = []
    for wanted in requests:
        hour, within = divmod(wanted, 72)
        district, mode = divmod(within, 3)
        for i, row in enumerate(rows):
            if (hour, district, mode) == row[:3]:
                answers.append(i)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def check(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(q) is int for q in requests) and len(set(requests)) > 1
    keys = set()
    for row in rows:
        assert type(row) is tuple and len(row) == 7
        assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
        key = project(row)
        assert type(key) is int
        hour, part = divmod(key, 72)
        assert (hour, *divmod(part, 3)) == row[:3]
        keys.add(key)
    assert len(keys) < len(rows)
    expected = naive(rows, requests)
    assert -1 in expected
    answer = special(rows, requests)
    assert type(answer) is tuple and all(type(i) is int for i in answer)
    assert answer == expected
    return answer, expected


def feed_order(rows):
    priorities = {}
    winners = {}
    for hour, district, mode, station, delay, count, value in rows:
        assert 0 <= hour < 4 and 0 <= district < 24 and mode in (0, 1, 2)
        assert station // 4 == district and 0 <= delay < 180
        assert (8, 9, 12)[mode] <= count <= 12
        slot = hour, district, mode
        rank = (delay, station) if mode == 0 else (12 - count, delay, station)
        if slot in priorities:
            assert priorities[slot] <= rank
        priorities[slot] = rank
        winners.setdefault(slot, station)
    assert any(winners[0, d, 0] != winners[1, d, 0] for d in range(24))
    assert any(winners[h, d, 0] != station
               for (h, d, mode), station in winners.items() if mode == 1)


def edges():
    a = (0, 0, 0, 0, 1, 8, -21)
    b = (0, 0, 0, 1, 2, 12, 4)
    c = (0, 0, 1, 1, 2, 12, 0)
    z = (3, 23, 2, 95, 3, 12, 72)
    for n in (256, 2048):
        rows = (a, b, c) + (b,) * (n - 4) + (z,)
        ask = (287, 0, 0, 1, 2, -1, 288, 287, 1, 72, -(1 << 30), (1 << 30) - 1)
        answer, _ = check(rows, ask)
        assert answer == (n - 1, 0, 0, 2, -1, -1, -1, n - 1, 2, -1, -1, -1)
    check((a,) * 256, (0, 1, -1) * 32)


def main():
    saved = []
    first = cases(1)
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and tuple(batch) == ("ordinary", "adverse")
        for label, pair in batch.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            feed_order(rows)
            answer, expected = check(rows, requests)
            saved.append((answer, expected))
            if seed == 2:
                assert rows != first[label][0] and requests != first[label][1]
            print(seed, label, len(rows), len(requests), answer.count(-1))
        assert batch == cases(seed)
    edges()
    assert all(a == b for a, b in saved)
    print("All checks passed")


if __name__ == "__main__":
    main()
