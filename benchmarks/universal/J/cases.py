"""Two matched lattice workloads and a timestamp conversion workload."""
from hashlib import shake_256
from math import gcd


def _draw(seed, label, size):
    # Expand only the seed into reproducible bytes. No item hashes are computed.
    # Hexadecimal encoding also works for very large integer seeds.
    text = hex(seed) if isinstance(seed, int) else str(seed)
    return shake_256(label + text.encode("utf-8")).digest(size)


def _segments(point):
    """Number of primitive intervals from the origin to this lattice point."""
    return gcd(*point)


def _grids(seed, repeat_skew):
    # Each pair has two variants. The coordinate ratio is exactly four
    # for one and slightly greater for the other. Low bits identify a pair.
    pairs = 96
    data = _draw(seed, b"grids/", 125*pairs)
    bases = []
    for i in range(pairs):
        p = i*125
        y = (1 << 508) | (int.from_bytes(data[p:p+62], "big") << 8) | (2*i+1)
        delta = int.from_bytes(data[p+62:p+125], "big") | 1
        bases.extend(((4*y, y), (4*y+delta, y)))

    # The first-pass sets and positions of equal keys match across workloads.
    # Changing scale preserves the Euclidean quotient sequence.
    ranks = _draw(seed, b"order/", 4*len(bases))
    points = []
    for stage in range(4):
        start = stage*len(bases)
        order = ranks[start:start+len(bases)]
        for j in sorted(range(len(bases)), key=order.__getitem__):
            # Odd slots repeat. Swap the work assigned to the two slots.
            x, y = bases[j if repeat_skew else j ^ 1]
            scale = 8 if j & 1 else 8+stage
            points.append((scale*x, scale*y))
    return points


def _events(seed):
    # Every eight events contain one adjacent pair with a shared clock tick.
    data = _draw(seed, b"events/", 8192)
    ns = 2_000_000_000
    rows = []
    for seq, draw in enumerate(data):
        pos = seq % 8
        if not pos:
            same = 1 + draw % 7
        if pos != same:
            ns += 10_000 + 900*draw
        rows.append([seq, ns])
    return rows


def _time_key(event):
    return event[1]


def _milliseconds(event):
    return event[1] // 1_000_000


def cases(seed):
    """Yield three independent batch factories, deterministic for integer seeds."""
    yield "j-skew-grid", _segments, lambda: _grids(seed, True), None
    yield "j-aligned-grid", _segments, lambda: _grids(seed, False), None
    yield "j-event-ms", _milliseconds, lambda: _events(seed), _time_key
