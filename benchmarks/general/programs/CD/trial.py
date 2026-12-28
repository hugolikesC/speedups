"""Reverse coverage analysis for bulk edits with independently writable lanes."""

from random import Random


def label():
    return (
        "Composite a shaded backdrop behind opaque dashboard panes",
        "Reconcile nightly quotes, event rates and promotions",
        "Format lines in a document with nested style overrides",
        "Apply cumulative fees with scattered one-night overrides",
    )


def _render(initial, steps):
    pixels = list(initial)
    for lo, hi, old, intercept, slope in steps:
        if old:
            new = 256 - old
            for x in range(lo, hi):
                shade = (intercept + slope * x) >> 8
                pixels[x] = (old * pixels[x] + new * shade + 128) >> 8
        else:
            for x in range(lo, hi):
                pixels[x] = (intercept + slope * x) >> 8
    return tuple(pixels)


def _quotes(initial, steps):
    prices = list(initial)
    for lo, hi, compound, rate, fee in steps:
        source = prices if compound else initial
        for i in range(lo, hi):
            prices[i] = (source[i] * rate + 500) // 1000 + fee
    return tuple(prices)


def _format(initial, steps):
    lines = list(initial)
    for lo, hi, wrap, prefix, suffix in steps:
        source = lines if wrap else initial
        for i in range(lo, hi):
            lines[i] = prefix + source[i] + suffix
    return tuple(lines)


def _execute(kind, initial, steps):
    if kind == 'paint':
        return _render(initial, steps)
    if kind == 'quotes':
        return _quotes(initial, steps)
    if kind == 'format':
        return _format(initial, steps)
    raise ValueError(kind)


def direct(payload):
    return _execute(*payload)


def _envelope(steps):
    """Control: drop dead writes and trim both ends of every surviving span."""
    covered = 0
    plan = []
    for op in reversed(steps):
        lo, hi, old, u, v = op
        span = (1 << hi) - (1 << lo)
        live = span & ~covered
        if not live:
            continue
        if live == span:
            plan.append(op)
        else:
            left = (live & -live).bit_length() - 1
            plan.append((left, live.bit_length(), old, u, v))
        if not old:
            covered |= span
    plan.reverse()
    return plan


def _clip(steps):
    """Clip each live operation to at most four intervals before replay."""
    covered = 0
    plan = []
    for op in reversed(steps):
        lo, hi, old, u, v = op
        span = (1 << hi) - (1 << lo)
        live = span & ~covered
        if not live:
            continue
        if not old:
            covered |= span
        if live == span:
            plan.append(op)
            continue

        # Count contiguous runs via the bit at the start of each run.
        # If highly fragmented, replay one enclosing interval instead.
        if (live & ~(live << 1)).bit_count() > 4:
            left = (live & -live).bit_length() - 1
            plan.append((left, live.bit_length(), old, u, v))
            continue
        while live:
            right = live.bit_length()
            holes = ((1 << right) - 1) ^ live
            left = holes.bit_length()
            plan.append((left, right, old, u, v))
            live &= (1 << left) - 1
    plan.reverse()
    return plan


def strong(payload):
    kind, initial, steps = payload
    return _execute(kind, initial, _envelope(steps))


def optimized(payload):
    kind, initial, steps = payload
    return _execute(kind, initial, _clip(steps))


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # A multilayer backdrop shows through narrow gutters between panes.
    width = 336 + pick(60)
    strip = tuple(32 + pick(16) for _ in range(width))
    strokes = []
    def ramp(lo, hi, old):
        left, right = 40 + pick(156), 40 + pick(156)
        slope = ((right - left) << 8) // (hi - lo)
        strokes.append((lo, hi, old, (left << 8) - slope * lo, slope))

    ramp(0, width, 0)
    for _ in range(26 + pick(6)):
        ramp(pick(width // 3), width - pick(width // 3), 96 + pick(150))
    for j in range(3):
        lo = j * width // 3 + 3 + pick(5)
        hi = (j + 1) * width // 3 - 3 - pick(5)
        ramp(lo, hi, 0)
        ramp(lo, lo + 2, 176)

    # Rolling quotes are superseded by progressively more specific event
    # rates. Discounts compound from the current quote within each band.
    days = 184 + pick(31)
    rack = tuple(9000 + 25 * pick(300) for _ in range(days))
    revisions = []
    for day in range(0, days - 56, 4):
        stop = min(days, day + 49 + pick(18))
        revisions.append((day, stop, False, 900 + pick(301), pick(400)))
        if pick(3):
            revisions.append((day, stop, True, 820 + pick(150), 0))
    event = days // 2 + pick(9) - 4
    for radius in range(74 + pick(7), 0, -2):
        lo, hi = event - radius, event + radius + 1
        revisions.append((lo, hi, False, 1450 - 4 * radius, pick(200)))
        if pick(3):
            revisions.append((lo, hi, True, 900 + pick(100), 0))

    # A document outline supplies parent styles, then more specific styles
    # on nested subsections. Raw text is preserved as the reset source.
    length = 480 + pick(60)
    lines = tuple('item %d / %d' % (i, pick(1000)) for i in range(length))
    styles = []
    for start in range(0, length, 160):
        lo, hi = start, min(start + 160, length)
        level = 0
        while hi - lo > 8:
            styles.append((lo, hi, False, '  ' * level + '- ', ''))
            if pick(2):
                styles.append((lo, hi, True, '[', ']'))
            lo += 2 + pick(5)
            hi -= 2 + pick(5)
            level += 1

    # Most adjustments depend on prior prices. Isolated later exceptions
    # leave a fragmented set of live nights in each wide adjustment.
    fees = []
    for _ in range(30 + pick(8)):
        fees.append((pick(20), days - pick(20), True,
                     985 + pick(36), pick(60)))
    for day in range(6, days, 11):
        i = day - pick(4)
        fees.append((i, i + 1, False, 920 + pick(120), pick(100)))

    return {
        'first': ('paint', strip, tuple(strokes)),
        'second': ('quotes', rack, tuple(revisions)),
        'third': ('format', lines, tuple(styles)),
        'adverse': ('quotes', rack, tuple(fees)),
    }
