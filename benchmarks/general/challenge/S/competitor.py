"""Refresh fixed mixtures from raw records and ordered batches, Python 3.10+."""

from itertools import accumulate, pairwise
from operator import itemgetter, mul
from struct import Struct


def _columns(rows, count, width):
    """Zero-extend one weight byte per row and read the vector as a number."""
    flat = bytearray().join(rows)
    digits = bytearray(width * len(rows))
    columns = []
    for key in range(count):
        digits[::width] = flat[key::count]
        columns.append(int.from_bytes(digits, "little"))
    return columns


def _light(rows, records, batches):
    # One column shared by three accumulators. Each channel fits 16 bits.
    size = len(rows) * 2
    weights = _columns(rows, len(records), 2)
    colors = list(records)
    red = green = blue = 0
    for w, (r, g, b) in zip(weights, colors):
        red += w * r
        green += w * g
        blue += w * b

    def render():
        return (red.to_bytes(size, "little")[1::2],
                green.to_bytes(size, "little")[1::2],
                blue.to_bytes(size, "little")[1::2])

    answers = [render()]
    for batch in batches:
        for key, rgb in batch:
            r, g, b = rgb
            x, y, z = colors[key]
            w = weights[key]
            red += w * (r - x)
            green += w * (g - y)
            blue += w * (b - z)
            colors[key] = rgb
        answers.append(render() if batch else answers[-1])
    return tuple(answers)


def _kit(rows, records, batches):
    weights = _columns(rows, len(records), 4)
    masses = [-((tare - gross) // units) for gross, tare, units in records]
    total = sum(map(mul, weights, masses))
    size = len(rows) * 4
    unpack = Struct(f"<{len(rows)}I").unpack
    answers = [unpack(total.to_bytes(size, "little"))]
    for batch in batches:
        before = total
        for key, (gross, tare, units) in batch:
            mass = -((tare - gross) // units)
            delta = mass - masses[key]
            if delta:
                total += weights[key] * delta
                masses[key] = mass
        answers.append(answers[-1] if before == total else
                       unpack(total.to_bytes(size, "little")))
    return tuple(answers)


def _translate(rows, lengths, records, batches):
    """Avoid a dense category index. Translate all windows in one pass."""
    events = b"".join(rows)
    spans = tuple(pairwise(accumulate(lengths, initial=0)))
    table = bytearray(256)
    for key, (level, muted) in enumerate(records):
        table[key] = level >= 3 and not muted

    def render():
        count = events.translate(table).count
        return bytes([count(1, lo, hi) >= 8 for lo, hi in spans])

    answers = [render()]
    for batch in batches:
        previous = table[:]
        for key, (level, muted) in batch:
            table[key] = level >= 3 and not muted
        answers.append(answers[-1] if previous == table else render())
    return tuple(answers)


def _histograms(rows, count):
    # Summing powers accumulates event frequencies in the bytes of one
    # integer. A singleton itemgetter returns a scalar, so handle it directly.
    basis = tuple(1 << (8 * key) for key in range(count))
    sums = []
    for row in rows:
        if len(row) > 255:
            # Preserves >= 8 for every subset, including after removals.
            # The caller ensures at most 31 categories for these rows.
            sums.append(sum(min(8, row.count(k)) * unit
                            for k, unit in enumerate(basis)))
        elif len(row) > 1:
            sums.append(sum(itemgetter(*row)(basis)))
        else:
            sums.append(basis[row[0]] if row else 0)
    if count <= 8:
        stride = 8
        matrix = Struct(f"<{len(rows)}Q").pack(*sums)
    else:
        stride = count
        matrix = b"".join(h.to_bytes(stride, "little") for h in sums)
    return [int.from_bytes(matrix[k::stride], "little") for k in range(count)]


_FLAGS = b"\x00" * 8 + b"\x01" * 248


def _log(rows, records, batches):
    count = len(records)
    size = len(rows)
    lengths = tuple(map(len, rows))
    longest = max(lengths, default=0)
    if longest < 8:
        return (bytes(size),) * (1 + len(batches))
    if (longest > 255 and count > 31) or size * count > sum(lengths):
        return _translate(rows, lengths, records, batches)

    columns = _histograms(rows, count)
    active = [level >= 3 and not muted for level, muted in records]
    total = sum(col for col, on in zip(columns, active) if on)
    answers = [total.to_bytes(size, "little").translate(_FLAGS)]
    for batch in batches:
        before = total
        for key, (level, muted) in batch:
            on = level >= 3 and not muted
            if on != active[key]:
                active[key] = on
                total = total + columns[key] if on else total - columns[key]
        answers.append(answers[-1] if before == total else
                       total.to_bytes(size, "little").translate(_FLAGS))
    return tuple(answers)


def competitor(payload):
    """Return the immutable initial reply and one complete reply per batch."""
    kind, rows, records, batches = payload
    if kind == "light":
        return _light(rows, records, batches)
    if kind == "kit":
        return _kit(rows, records, batches)
    if kind == "log":
        return _log(rows, records, batches)
    raise ValueError("Unknown mixture")
