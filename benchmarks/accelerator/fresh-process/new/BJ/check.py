"""Check the generator contract and consistency of the meter reports."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_case(seed, n, q):
    payload = generate(seed, n, q)
    assert type(payload) is tuple and len(payload) == 2
    assert payload == generate(seed, n, q)
    rows, requests = payload
    assert type(rows) is tuple and len(rows) == n
    assert type(requests) is tuple and len(requests) == q
    assert generate(seed, n, q // 2) == (rows, requests[:q // 2])

    parked = False
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        speed, energy = row
        assert type(speed) is int and 0 <= speed < 400
        assert type(energy) is int and -(2**31) <= energy < 2**31
        if speed >= 250:
            parked = True
        if speed <= 200:
            parked = False
        if parked or speed <= 30:
            assert -54000 <= energy <= -21000 and energy % 1500 == 0
        elif speed >= 120:
            assert 0 < energy < 18_000_000

    reports = 0
    for index, request in enumerate(requests):
        assert type(request) is tuple and len(request) == 4
        assert all(type(x) is int for x in request)
        left, right, low, high = request
        assert 0 <= left < right <= n and 0 <= low < high <= 400
        if high == 400:
            # Each finished histogram partitions the same time window.
            limits = (0, 30, 60, 90, 120, 180, 250, 400)
            assert index >= 6
            assert requests[index - 6:index + 1] == tuple(
                (left, right, a, b) for a, b in zip(limits, limits[1:])
            )
            assert any(
                left % duration == 0 and right == min(n, left + duration)
                for duration in (48, 144, 1008, 4032)
            )
            reports += 1
    if q >= 700:
        assert 0 < reports * 7 < q
    return payload


if __name__ == "__main__":
    previous = None
    for seed in (7, 118, 931):
        for n, q in ((1, 0), (1, 4), (127, 30), (144, 19), (4057, 120), (3000, 700)):
            rows, requests = check_case(seed, n, q)
        if previous is not None:
            assert rows != previous[0] and requests != previous[1]
        previous = rows, requests
    for n, q in ((0, 1), (1, -1)):
        try:
            generate(7, n, q)
        except ValueError:
            continue
        raise AssertionError("Invalid dimensions accepted")
    print("All generator checks passed")
