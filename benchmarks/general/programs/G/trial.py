"""Map immutable records over a batch of possibly overlapping slices."""

from functools import cache
from struct import Struct


def label():
    return (
        "Expand tabs in source excerpts around clustered diagnostics",
        "Decode accelerometer packets around bursts of equipment alarms",
        "Count inked pixels per scanline for overlapping print preview crops",
        "Expand repeated form lines in disjoint report sections",
    )


def _converter(kind):
    if kind == "tabs":
        return str.expandtabs
    if kind == "packets":
        return Struct("<IhhhH").unpack
    if kind == "ink":
        return int.bit_count
    raise ValueError(kind)


def _separate(convert, rows, requests):
    return tuple(tuple(map(convert, rows[a:b])) for a, b in requests)


def _by_value(convert, rows, requests):
    return _separate(cache(convert), rows, requests)


def _plan(n, requests):
    plan = []
    for index, (a, b) in enumerate(requests):
        lo, hi, _ = slice(a, b).indices(n)
        if lo < hi:
            plan.append((lo, hi, index))
    return plan


def _control(convert, rows, requests):
    """Use one dense table when it costs at most one conversion per demand."""
    if len(requests) <= 1:
        return _separate(convert, rows, requests)
    plan = _plan(len(rows), requests)
    if not plan:
        return ((),) * len(requests)
    start, stop, demand = len(rows), 0, 0
    for a, b, _ in plan:
        if a < start:
            start = a
        if b > stop:
            stop = b
        demand += b - a
    if demand < stop - start:
        return _by_value(convert, rows, requests)
    table = tuple(map(convert, rows[start:stop]))
    answers = [()] * len(requests)
    for a, b, index in plan:
        answers[index] = table[a-start:b-start]
    return tuple(answers)


def map_ranges(convert, rows, requests):
    """One conversion per requested position across a static batch.

    Records and results are immutable. The total function must be independent
    of position, evaluation order and caller state. Endpoints follow Python
    slice semantics. Replies follow request order, including duplicates.
    """
    if len(requests) <= 1:
        return _separate(convert, rows, requests)
    plan = _plan(len(rows), requests)
    plan.sort()
    answers = [()] * len(requests)
    i, size = 0, len(plan)
    while i < size:
        start, stop, index = plan[i]
        j = i + 1
        while j < size and plan[j][0] < stop:
            if plan[j][1] > stop:
                stop = plan[j][1]
            j += 1
        block = tuple(map(convert, rows[start:stop]))
        if j == i + 1:
            answers[index] = block
        else:
            for k in range(i, j):
                a, b, index = plan[k]
                answers[index] = block[a-start:b-start]
        del block
        i = j
    return tuple(answers)


def direct(payload):
    kind, rows, requests = payload
    return _separate(_converter(kind), rows, requests)


def strong(payload):
    kind, rows, requests = payload
    return _control(_converter(kind), rows, requests)


def optimized(payload):
    kind, rows, requests = payload
    return map_ranges(_converter(kind), rows, requests)


def cases(seed):
    from random import Random

    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    # Include the surrounding source for each diagnostic, in diagnostic order.
    lines = tuple(f"\tchannel_{i:04}\tsetting_{draw(80):02}\t=\t{draw(10000):04}\tunits"
                  for i in range(4096))
    hits = (base + 3*j + draw(3) for j in range(12) for base in (128, 1150, 2380, 3840))
    excerpts = tuple((hit - 32, hit + 33) for hit in hits)

    # Captured records contain a millisecond tick, three axes and a status word.
    pack = Struct("<IhhhH").pack
    tick = 10000 + draw(10000)
    packets = tuple(pack(tick + 10*i, draw(4096)-2048, draw(4096)-2048,
                         draw(4096)-2048, draw(16)) for i in range(3000))
    alarms = (base + 3*j + draw(3) for base in (210, 1420, 2820) for j in range(14))
    clips = tuple((t - 128 - draw(48), t + 32 + draw(36)) for t in alarms)

    # A 144-dot monochrome print roll. Export nested crops around two marks.
    rows = tuple((draw(1 << 48) << 96) | (draw(1 << 48) << 48) | draw(1 << 48)
                 for _ in range(8192))
    marks = (430 + draw(80), 7660 + draw(80))
    crops = tuple((m - radius, m + radius + draw(3))
                  for radius in range(96, 216, 5) for m in marks)

    # Separate forms use the same tabbed line vocabulary at different offsets.
    forms = tuple(f"\tarea\t{draw(4)}\t\titem\t{draw(3)}\t\tstatus\topen" for _ in range(1600))
    starts = (20*i + draw(6) for i in range(80))
    sections = tuple((a, a + 10) for a in starts)
    return {
        "first": ("tabs", lines, excerpts),
        "second": ("packets", packets, clips),
        "third": ("ink", rows, crops),
        "adverse": ("tabs", forms, sections),
    }
