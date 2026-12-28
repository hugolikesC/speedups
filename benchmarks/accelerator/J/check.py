"""Compare complete frame results with direct calls and physical row fits."""

from math import gcd

import workload


def integer(n):
    assert type(n) is int and abs(n) < 2**63


def fit(length, size):
    used = count = 0
    while used + size <= length:
        count += 1
        used += size + 20
    return count


def physical(item):
    # Use the original bed dimensions. Try both row counts independently.
    w, h = divmod(item, 65536)
    if w <= 0 or h == 0:
        return 0
    first, second = fit(1980, w), fit(1980, h)
    rows = fit(2780, h) if first else 0
    turns = fit(2780, w) if second else 0
    best = 0
    for i in range(rows + 1):
        for j in range(turns + 1):
            if i * h + j * w + 20 * max(0, i + j - 1) > 2780:
                break
            best = max(best, i * first + j * second)
    return best


def check_payload(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    before = repr(payload)
    assert before.isascii() and len(before) <= 2**20
    expected = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        row = []
        for item in items:
            integer(item)
            score = workload.score(item)
            integer(score)
            assert score == physical(item), item
            result = workload.post(score)
            integer(result)
            if score:
                assert result % 5 == 0
                assert (result - 7) * score < 500 <= (result - 2) * score
            else:
                assert result == -1
            row.append(result)
        expected.append(tuple(row))
    assert 1024 <= sum(map(len, expected)) <= 24000
    actual = workload.special(payload)
    assert repr(payload) == before
    assert type(actual) is tuple and actual == tuple(expected)
    for row in actual:
        assert type(row) is tuple
        for value in row:
            integer(value)
    assert repr(actual).isascii() and len(repr(actual)) <= 2**20
    return actual, tuple(expected)


def coverage(frames):
    # Count row choices per distinct request, excluding trivial geometries.
    items = [item for _, row in frames for item in row]
    distinct = dict.fromkeys(items)
    eligible = direct = limit = 0
    for item in distinct:
        w, h = sorted(divmod(item, 65536))
        x, y = w + 20, h + 20
        a, b, rows = 2000 // x, 2000 // y, 2800 // y
        if not b or a == b:
            continue
        eligible += 1
        period = b // gcd(a, b)
        counts = [i * a + (2800 - i * y) // x * b for i in range(rows + 1)]
        assert 1 <= period <= rows
        for old, new in zip(counts, counts[period:]):
            if a * x > b * y:
                assert new >= old
            else:
                assert new <= old
        direct += len(counts)
        limit += period
    print(f"{len(items)} items, {len(distinct)} distinct, {eligible} mixed layouts, "
          f"{direct} row choices versus at most {limit}")


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    name = workload.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    # At 58 by 98 mm, zero, one and two tall rows yield 8, 9 and 8 labels.
    example = (580 << 16) | 980
    assert workload.score(example) == 9 and workload.post(9) == 60
    assert workload.score((980 << 16) | 580) == 9
    assert workload.score((1980 << 16) | 2780) == 1
    assert workload.score((1981 << 16) | 2780) == 0

    # One bound can close a quote without knowing the actual maximum.
    same_pack = (130 << 16) | 640
    assert workload.score(same_pack) == 55
    assert workload.post(54) == workload.post(55) == 15
    # Here a later mixed layout crosses into the next smaller pack count.
    saves_pack = (235 << 16) | 280
    assert workload.score(saves_pack) == 65
    assert workload.post(60) == 15 and workload.post(65) == 10
    for count in range(1, 95 * 133 + 1):
        quote = workload.post(count)
        assert quote % 5 == 0 and (quote - 7) * count < 500 <= (quote - 2) * count

    sizes = (1, 2, 19, 20, 21, 40, 50, 100, 180, 230, 280, 380, 480, 580,
             780, 980, 1380, 1980, 1981, 2780, 2781, 65535)
    edge = tuple((a << 16) | b for a in sizes for b in sizes)
    edge += (0, -1, 65536, 2**63 - 1, example, same_pack, saves_pack)
    saved = [check_payload(((), tuple(((), edge) for _ in range(8))))]
    first = None
    for seed in (1, 2):
        data = workload.cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == workload.cases(seed) and workload.label() == name
        for case, payload in data.items():
            if first is not None:
                assert first[case] != payload
            saved.append(check_payload(payload))
            print(seed, case, end="  ")
            coverage(payload[1])
        first = data
    assert all(reply == expected for reply, expected in saved)
    print("All checks passed")


if __name__ == "__main__":
    main()
