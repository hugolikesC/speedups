"""Exact periodic byte-frame folds. Run with Python 3.10 or newer."""

from collections import Counter
from itertools import accumulate


def direct(data, start=0, drain=0, area=True, *, meter=None):
    """One frame. Debit drain per tick and charge post-tick state or input volume."""
    n = len(data)
    total = sum(data)
    if area:
        cost = sum(accumulate(data)) + n * start - drain * (n * (n + 1) // 2)
    else:
        cost = total
    if meter is not None:
        meter["reductions"] += 1
        meter["items"] += n * (3 if area else 1)
    return start + total - n * drain, cost


def jump(data, start=0, drain=0, area=True, *, period=1, min_skip=None, meter=None):
    """Check one candidate lag. A wrong hint is safe. Input must be exact bytes."""
    n, p = len(data), period
    if min_skip is None:
        min_skip = 128 if area else n  # Default to sum alone for raw volume.
    if n < 2 * p or n - p < 2 or n - p < min_skip:
        return direct(data, start, drain, area, meter=meter)

    first = data[0]
    if first != data[p]:
        if meter is not None:
            meter["edges"] += 1
        return direct(data, start, drain, area, meter=meter)
    if meter is not None:
        meter["edges"] += 2
    if data[-1] != data[-p - 1]:
        return direct(data, start, drain, area, meter=meter)

    # Check all interior pairs at distance p in one native prefix comparison.
    view = memoryview(data)
    if meter is not None:
        meter["prefix_calls"] += 1
        meter["offered"] += n - p - 2
        meter["views"] += 2
    if not data.startswith(view[p + 1:-1], 1):
        return direct(data, start, drain, area, meter=meter)

    if meter is not None:
        meter["jumps"] += 1
    if p == 1:
        delta = first - drain
        cost = n * start + delta * (n * (n + 1) // 2) if area else n * first
        return start + n * delta, cost

    # Split one period at the remainder. Each representative byte is folded once.
    q, r = divmod(n, p)
    if meter is not None:
        meter["views"] += 1 + bool(r)
    if r:
        tail, fee = direct(view[:r], 0, drain, area, meter=meter)
    else:
        tail = fee = 0
    delta, rest = direct(view[r:p], tail, drain, area, meter=meter)
    cost = q * (fee + rest) + fee
    if area:
        cost += n * start + delta * (p * (q * (q - 1) // 2) + q * r)
    return start + q * delta + tail, cost


def stepwise(data, start, drain, area):
    cost = 0
    for value in data:
        start += value - drain
        cost += start if area else value
    return start, cost


def demo():
    cycle = bytes((6, 5, 2, 0, 0, 4, 3))
    weekly = cycle * 1024 + cycle[:3]
    # A one-byte defect just before the last sampled pair defeats the proof.
    late = weekly[:-2] + bytes((255, weekly[-1]))
    rows = (
        ("motion", bytes((129,)) * 8192, -9, 128, True, 1, None),
        ("stock", weekly, 200, 3, True, 7, None),
        ("snapshots", bytes((1, 3, 0, 7)) * 1024, 80, 0, True, 4, None),
        ("short", cycle * 4, 1, 3, True, 7, None),
        ("wrong-lag", weekly, 200, 3, True, 1, None),
        ("late-defect", late, 200, 3, True, 7, None),
        ("two-copies", bytes(range(256)) * 2, 17, 128, True, 256, None),
        ("volume", weekly, 200, 3, False, 7, None),
        ("volume-probe", weekly, 200, 3, False, 7, 1),
    )
    print("case n direct_items jump_items folds edges prefix_calls offered views jumps reply")
    for name, data, start, drain, area, p, floor in rows:
        before, after = Counter(), Counter()
        args = (data, start, drain, area)
        expected = direct(*args, meter=before)
        got = jump(*args, period=p, min_skip=floor, meter=after)
        assert got == expected == stepwise(*args)
        print(name, len(data), before["items"], after["items"], after["reductions"],
              after["edges"], after["prefix_calls"], after["offered"],
              after["views"], after["jumps"], got)


if __name__ == "__main__":
    demo()
