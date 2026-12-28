"""Pack fixed mixtures into bounded lanes and fold event counts by position."""

from itertools import accumulate, chain, repeat
from operator import itemgetter, le
from struct import Struct


def _writes(batch, count):
    # Once a batch exceeds the catalog there must be a redundant assignment.
    # Keys are independent and only the committed snapshot is observable.
    return dict(batch).items() if len(batch) > count else batch


def _mutable(batches):
    return set(map(itemgetter(0), chain.from_iterable(batches)))


def _light(rows, records, batches):
    # A pair of adjacent 16-bit totals needs only a 24-bit color multiplier.
    # Extract the narrow weights from the very same expanded column.
    n = len(rows)
    k = len(records)
    raw = bytearray().join(rows)
    padded = bytearray(4 * n)
    load = int.from_bytes
    live = _mutable(batches) if len(batches) < k else None
    columns = [None] * k
    colors = []
    rg = blue = 0
    for i, (r, g, b) in enumerate(records):
        pair = r + (g << 16)
        colors.append((pair, b))
        keep = live is None or i in live
        if not keep and not (pair or b):
            continue
        padded[::4] = raw[i::k]
        wide = load(padded, 'little')
        narrow = load(padded[::2], 'little')
        if keep:
            columns[i] = wide, narrow
        rg += wide * pair
        blue += narrow * b
    del raw, padded

    data = rg.to_bytes(4 * n, 'little')
    red, green = data[1::4], data[3::4]
    b_plane = blue.to_bytes(2 * n, 'little')[1::2]
    answers = [(red, green, b_plane)]
    for batch in batches:
        before, old_blue = rg, blue
        for i, (r, g, b) in _writes(batch, k):
            pair = r + (g << 16)
            previous, last = colors[i]
            wide, narrow = columns[i]
            rg += wide * (pair - previous)
            blue += narrow * (b - last)
            colors[i] = pair, b
        if rg != before:
            data = rg.to_bytes(4 * n, 'little')
            red, green = data[1::4], data[3::4]
        if old_blue != blue:
            b_plane = blue.to_bytes(2 * n, 'little')[1::2]
        answers.append((red, green, b_plane))
    return tuple(answers)


def _grams(record):
    gross, tare, units = record
    return -((tare - gross) // units)


def _kit(rows, records, batches):
    masses = list(map(_grams, records))
    k = len(records)
    # The byte weight bound alone sometimes certifies half-size lanes.
    # Only scan future assignments if the initial state passes this test.
    width = 4
    remaining = 65535 // 255 - sum(masses)
    if remaining >= 0:
        maxima = masses.copy()
        for i, record in chain.from_iterable(batches):
            mass = _grams(record)
            if mass > maxima[i]:
                remaining -= mass - maxima[i]
                if remaining < 0:
                    break
                maxima[i] = mass
        else:
            width = 2

    raw = bytearray().join(rows)
    size = width * len(rows)
    digits = bytearray(size)
    load = int.from_bytes
    live = _mutable(batches) if len(batches) < k else None
    columns = [None] * k
    total = 0
    for i, mass in enumerate(masses):
        keep = live is None or i in live
        if not keep and not mass:
            continue
        digits[::width] = raw[i::k]
        weight = load(digits, 'little')
        if keep:
            columns[i] = weight
        total += weight * mass
    del digits, raw

    unpack = Struct(f'<{len(rows)}' + ('H' if width == 2 else 'I')).unpack
    answers = [unpack(total.to_bytes(size, 'little'))]
    # Keep one additional distinct packed value for reversals.
    back = back_answer = None
    for batch in batches:
        before = total
        for i, (gross, tare, units) in _writes(batch, k):
            mass = -((tare - gross) // units)
            delta = mass - masses[i]
            if delta:
                total += columns[i] * delta
                masses[i] = mass
        if total == before:
            answers.append(answers[-1])
        else:
            answer = back_answer if total == back else unpack(total.to_bytes(size, 'little'))
            back, back_answer = before, answers[-1]
            answers.append(answer)
    return tuple(answers)


def _fold(rows, lengths, k, longest):
    """Build all count columns without a Python operation per event or cell."""
    n = len(rows)
    # Position-major order. 255 is a spare byte in this branch.
    padded = b''.join(row.ljust(longest, b'\xff') for row in rows)
    matrix = b''.join(padded[i::longest] for i in range(longest))
    del padded
    cuts = []
    height = longest
    while height > 1:
        height = (height + 1) // 2
        shift = 8 * n * height
        cuts.append((shift, (1 << shift) - 1))

    # The remaining column follows from disjointness of the categories.
    remainder = int.from_bytes(bytes(lengths), 'little')
    columns = []
    selector = bytearray(256)
    for key in range(k - 1):
        selector[key] = 1
        x = int.from_bytes(matrix.translate(selector), 'little')
        selector[key] = 0
        for shift, mask in cuts:
            x = (x & mask) + (x >> shift)
        columns.append(x)
        remainder -= x
    columns.append(remainder)
    return columns


def _bounds(rows, active, keys):
    """Replace any already decided window with an empty placeholder."""
    table = active.ljust(256, b'\0')
    for i in keys:
        table[i] = 2
    base = bytearray()
    pending = []
    for row in rows:
        labels = row.translate(table)
        lower = labels.count(1)
        if lower >= 8:
            base.append(8)
            pending.append(b'')
        elif lower + labels.count(2) < 8:
            base.append(0)
            pending.append(b'')
        else:
            base.append(lower)
            pending.append(row)
    return base, pending


def _project(rows, base, active, keys):
    """Only unresolved rows and written categories can affect the answer."""
    # Capping one category at eight preserves the test for every subset.
    wide = 8 * (len(keys) + 1) > 255
    if wide:
        pack = Struct(f'<{len(rows)}H').pack

    def encode(counts):
        clipped = map(min, counts, repeat(8))
        return int.from_bytes(pack(*clipped) if wide else bytes(clipped), 'little')

    total = int.from_bytes(pack(*base) if wide else base, 'little')
    columns = [0] * len(active)
    for i in keys:
        columns[i] = encode(map(bytes.count, rows, repeat(i)))
        if active[i]:
            total += columns[i]
    return columns, total, wide


def _scan(rows, lengths, active, batches):
    """Use complete reclassification when building columns is unattractive."""
    table = active.ljust(256, b'\0')
    events = b''.join(rows)
    boundaries = tuple(accumulate(lengths, initial=0))
    ends = boundaries[1:]

    def flags():
        count = events.translate(table).count
        counts = map(count, repeat(1), boundaries, ends)
        return bytes(map(le, repeat(8), counts))

    answers = [flags()]
    for batch in batches:
        previous = table[:]
        for i, (level, muted) in _writes(batch, len(active)):
            table[i] = level >= 3 and not muted
        answers.append(answers[-1] if previous == table else flags())
    return tuple(answers)


def _log(rows, records, batches):
    n = len(rows)
    k = len(records)
    lengths = tuple(map(len, rows))
    longest = max(lengths, default=0)
    if longest < 8:
        return (bytes(n),) * (len(batches) + 1)
    active = bytearray(level >= 3 and not muted for level, muted in records)
    events = sum(lengths)
    frames = len(batches)

    # Avoid charging a short, broadly replaced history for an index.
    if not any(batches):
        table = active.ljust(256, b'\0')
        first = bytes(row.translate(table).count(1) >= 8 for row in rows)
        return (first,) * (frames + 1)
    if frames <= k and 2 * sum(map(len, batches)) >= frames * k:
        return _scan(rows, lengths, active, batches)

    keys = _mutable(batches)
    if (k < 256 and longest <= 255 and frames >= k and 2 * len(keys) >= k
            and n * k <= events and n * longest <= 2 * events):
        columns = _fold(rows, lengths, k, longest)
        total = sum(c for c, on in zip(columns, active) if on)
        wide = False
    else:
        if len(keys) >= frames:
            return _scan(rows, lengths, active, batches)
        base, pending = _bounds(rows, active, keys)
        if not any(pending):
            return (bytes(base).translate(b'\0' * 8 + b'\1' * 248),) * (frames + 1)
        columns, total, wide = _project(pending, base, active, keys)

    if wide:
        # Bias each 16-bit sum by 256 - 8. The high byte is nonzero exactly
        # when the original count was at least eight.
        total += int.from_bytes(b'\xf8\0' * n, 'little')
        nonzero = b'\0' + b'\1' * 255

        def render(value):
            return value.to_bytes(2 * n, 'little')[1::2].translate(nonzero)
    else:
        threshold = b'\0' * 8 + b'\1' * 248

        def render(value):
            return value.to_bytes(n, 'little').translate(threshold)

    answers = [render(total)]
    back = back_answer = None
    for batch in batches:
        before = total
        for i, (level, muted) in _writes(batch, k):
            enabled = level >= 3 and not muted
            if enabled != active[i]:
                active[i] = enabled
                total = total + columns[i] if enabled else total - columns[i]
        if total == before:
            answers.append(answers[-1])
        else:
            answer = back_answer if total == back else render(total)
            back, back_answer = before, answers[-1]
            answers.append(answer)
    return tuple(answers)


def improved(payload):
    """Return the initial result and each complete committed snapshot."""
    kind, rows, records, batches = payload
    if not rows:
        empty = {'light': (b'', b'', b''), 'log': b'', 'kit': ()}[kind]
        return (empty,) * (1 + len(batches))
    if kind == 'light':
        return _light(rows, records, batches)
    if kind == 'kit':
        return _kit(rows, records, batches)
    if kind == 'log':
        return _log(rows, records, batches)
    raise ValueError('unknown mixture')
