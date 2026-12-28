"""Independent scalar checks and a deterministic hit-rate crossover."""

from collections import Counter
from itertools import product

from experiment import direct, jump, stepwise


def check(data, period, start, drain, area, floor):
    m = Counter()
    args = data, start, drain, area
    result = jump(*args, period=period, min_skip=floor, meter=m)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == direct(*args) == stepwise(*args), (data, period, result)
    n = len(data)
    threshold = (128 if area else n) if floor is None else floor
    eligible = n >= 2 * period and n - period >= max(2, threshold)
    hit = eligible and all(b == data[i % period] for i, b in enumerate(data))
    assert m["jumps"] == int(hit)
    if hit:
        assert m["offered"] + m["edges"] == n - period
        assert m["items"] == (period if period > 1 else 0) * (3 if area else 1)
    else:
        assert m["items"] == n * (3 if area else 1)


def boundaries():
    count = 0
    for n in range(9):
        for word in product((0, 255), repeat=n):
            for p in range(1, n + 2):
                for area in (False, True):
                    check(bytes(word), p, -31, 120, area, 1)
                    count += 1
    for p in (1, 2, 3, 7, 64, 127, 128, 257):
        pattern = bytes((19 * i + 81) % 256 for i in range(p))
        for n in (p + 127, p + 128, 2 * p - 1, 2 * p, 7 * p + p // 2, 1025):
            frame = (pattern * (n // p + 1))[:n]
            for area in (False, True):
                check(frame, p, -(1 << 130), 1 << 90, area, None)
                count += 1
    return count


def mix(hits):
    unit = bytes((6, 5, 2, 0, 0, 4, 3))
    good = unit * 1024 + unit[:3]
    bad = good[:-2] + bytes((255, good[-1]))
    before, after = Counter(), Counter()
    a = b = 5000
    left, right = [], []
    for i in range(3):
        frame = good if i < hits else bad
        a, charge = direct(frame, a, 3, meter=before)
        left.append((a, charge))
        expected = stepwise(frame, b, 3, True)
        b, charge = jump(frame, b, 3, period=7, meter=after)
        assert (b, charge) == expected
        right.append((b, charge))
    assert left == right and after["jumps"] == hits
    # Each proven frame or last-interior-pair miss offers all lag pairs.
    visits = after["items"] + 2 * (after["edges"] + after["offered"])
    margin = before["items"] - visits
    assert margin == (3 * hits - 6) * (len(good) - 7)
    print(hits, before["items"], visits, margin)


if __name__ == "__main__":
    print("Boundary and exhaustive checks passed:", boundaries())
    print("hits_of_3 direct_items candidate_operands margin")
    for successes in range(4):
        mix(successes)
