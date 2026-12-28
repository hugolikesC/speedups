"""Materialize requested prefixes using positions, strides and packed ramps."""

from itertools import accumulate, compress, count, repeat
from operator import floordiv


def _columns(layout):
    n = len(layout)
    tabs = layout.count(9)
    if not tabs:
        return tuple(range(1, n + 1))
    if tabs == n:
        return tuple(range(8, 8 * (n + 1), 8))
    if n < 3 * 8 or 4 * tabs > n:
        values = []
        x = 0
        for token in layout:
            if token == 9:
                x |= 7
            x += 1
            values.append(x)
        return tuple(values)

    # A normal character selects its cell. Every eighth cell is selected
    # even inside a tab, since a tab ends at the very first such cell.
    cells = bytearray(layout).expandtabs(8)
    cells[7::8] = b'\x01' * (len(cells) // 8)
    return tuple(compress(count(1), cells.replace(b' ', b'\x00')))


def _inventory(source, n):
    stock, capacity, week = source
    weeks, tail = divmod(n, 7)
    levels = []

    # F(s) for one complete week is a clipped translation. After one
    # warm-up week, bulk emit any long run in its translation region.
    if weeks > 2 * len(week) and capacity >= 0:
        offsets = tuple(accumulate(week))
        gain = offsets[-1]
        if gain:
            for delta in week:
                stock += delta
                if stock < 0:
                    stock = 0
                elif stock > capacity:
                    stock = capacity
                levels.append(stock)
            weeks -= 1
            lo, hi = -min(offsets), capacity - max(offsets)
            if lo <= stock <= hi:
                distance = hi - stock if gain > 0 else stock - lo
                span = min(weeks, 1 + distance // abs(gain))
                if span >= len(week):
                    levels.extend(repeat(None, 7 * span))
                    shift = gain * span
                    for day, offset in enumerate(offsets, 7):
                        first = stock + offset
                        levels[day::7] = range(first, first + shift, gain)
                    stock += shift
                    weeks -= span

    for left in range(weeks - 1, -1, -1):
        start = stock
        for delta in week:
            stock += delta
            if stock < 0:
                stock = 0
            elif stock > capacity:
                stock = capacity
            levels.append(stock)
        if stock == start and (left or tail):
            cycle = levels[-7:]
            levels.extend(cycle * left)
            levels.extend(cycle[:tail])
            return tuple(levels)
    for delta in week[:tail]:
        stock += delta
        if stock < 0:
            stock = 0
        elif stock > capacity:
            stock = capacity
        levels.append(stock)
    return tuple(levels)


def _axis(length):
    # One 8-bit sample index per 32-bit lane, low index first.
    indexes = bytearray(4 * length)
    indexes[::4] = bytes(range(length))
    return (int.from_bytes(indexes, 'little'),
            int.from_bytes(b'\x01\x00\x00\x00' * length, 'little'))


def _line(source, n, axis):
    y, end, width = source
    rise = end - y
    if not rise or n == 1:
        return (y,) * n
    if width * n <= 1 << 16 and ((-128 <= y <= 127 and -128 <= end <= 127) or
                               (0 <= y <= 255 and 0 <= end <= 255)):
        # n <= width + 1 and n * width <= 65536 imply n <= 256.
        # Round both coefficients upwards. The excess at each sample
        # is strictly less than one unit of the original numerator.
        ramp, ones = axis
        intercept = ((y + 256) << 16) - ((-(width // 2) << 16) // width)
        slope = -((-rise << 16) // width)
        packed = ones * intercept + ramp * slope
        # Higher lanes can extrapolate past the requested endpoint.
        packed &= (1 << (32 * n)) - 1
        lanes = memoryview(packed.to_bytes(4 * n, 'little'))
        if y < 0 or end < 0:
            lanes = lanes.cast('b')
        return tuple(lanes[2::4])
    quotient, remainder = divmod(rise, width)
    if not remainder:
        return tuple(range(y, y + n * quotient, quotient))
    first = y * width + width // 2
    return tuple(map(floordiv, range(first, first + n * rise, rise), repeat(width)))


def _gather(full, requests, peak, aliases):
    # Bound the total number of potentially repeated tuple positions.
    if peak * len(requests) <= 4096:
        for i, owner in aliases.items():
            full[i] = full[owner]
        return tuple([full[i][:n] for i, n in requests])
    if type(full) is list and sum(map(len, full)) + len(full) <= 8 * len(requests):
        tables = []
        for row in full:
            slots = [None] * (len(row) + 1)
            slots[-1] = row
            tables.append(slots)
        for i, owner in aliases.items():
            tables[i] = tables[owner]
        out = []
        for i, n in requests:
            slots = tables[i]
            prefix = slots[n]
            if prefix is None:
                prefix = slots[n] = slots[-1][:n]
            out.append(prefix)
        return tuple(out)
    # A large length with very few requests need not allocate a large table.
    if aliases:
        requests = tuple((aliases.get(i, i), n) for i, n in requests)
    answers = dict.fromkeys(requests)
    for pair in answers:
        i, n = pair
        answers[pair] = full[i][:n]
    return tuple(map(answers.__getitem__, requests))


def improved(payload):
    tag, sources, requests = payload
    if not requests:
        return ()
    # Reuse the maximum-length slots for the actual source products.
    single = True
    if len(sources) > 4 * len(requests):
        full = {}
        for i, n in requests:
            previous = full.get(i, -1)
            if n != previous:
                if previous >= 0:
                    single = False
                if n > previous:
                    full[i] = n
        peak = max(full.values())
        active = full.items()
    else:
        full = [-1] * len(sources)
        for i, n in requests:
            previous = full[i]
            if n != previous:
                if previous >= 0:
                    single = False
                if n > previous:
                    full[i] = n
        peak = max(full)
        active = enumerate(full)

    if not peak:
        return ((),) * len(requests)

    # Share both the computation and all shorter prefix slots. An alias
    # uses an empty row until gathering so its positions cost no storage.
    aliases = {}
    owners = {}
    if tag == "columns":
        mask = b'\x01' * 9 + b'\x09' + b'\x01' * 246
        for i, n in active:
            if n <= 0:
                full[i] = ()
                continue
            key = sources[i][:n].translate(mask)
            owner = owners.setdefault(key, i)
            if owner == i:
                full[i] = _columns(key)
            elif single:
                full[i] = full[owner]
            else:
                aliases[i] = owner
                full[i] = ()
    elif tag in ("inventory", "line"):
        for i, n in active:
            if n <= 0:
                full[i] = ()
                continue
            owner = owners.setdefault(sources[i], i)
            if owner != i:
                if n != full[owner]:
                    single = False
                if n > full[owner]:
                    full[owner] = n
                aliases[i] = owner
                full[i] = ()
        if tag == "inventory":
            for i in owners.values():
                full[i] = _inventory(sources[i], full[i])
        else:
            axis = _axis(min(peak, 256))
            for i in owners.values():
                full[i] = _line(sources[i], full[i], axis)
    else:
        raise ValueError("unknown operation")
    if single:
        for i, owner in aliases.items():
            full[i] = full[owner]
        return tuple([full[i] for i, _ in requests])
    return _gather(full, requests, peak, aliases)
