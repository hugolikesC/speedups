"""Online updates to summaries of immutable byte streams. Python 3.10+."""

from collections import Counter
from itertools import accumulate
from operator import itemgetter
from random import Random


# Budget in whole-input byte counts before switching to full histograms.
SCAN_LIMIT = 32


def _initial(kind, groups, table):
    if kind == "services":
        return [group.translate(table).count(1) for group in groups]
    return [sum(group.translate(table)) for group in groups]


def _answer(kind, groups, totals):
    if kind == "image":
        # Grayscale thumbnail in tile order. Round halves upward.
        return bytes((s + len(g) // 2) // len(g) for g, s in zip(groups, totals))
    if kind == "archive":
        # Eight header bytes per block. Pad each block to a 16-byte boundary.
        sizes = ((s + 23) & -16 for s in totals)
        return tuple(accumulate(sizes, initial=0))
    if kind == "services":
        # The stable sort preserves ascending service ID on ties.
        return tuple(sorted(enumerate(totals), key=itemgetter(1), reverse=True))
    raise ValueError(kind)


def direct(payload):
    """Find the effect of each actual change directly with native byte counts."""
    kind, groups, original, edits = payload
    table = bytearray(original)
    totals = _initial(kind, groups, table)
    last = _answer(kind, groups, totals)
    answers = [last]
    for code, value in edits:
        diff = value - table[code]
        if diff:
            table[code] = value
            for i, group in enumerate(groups):
                totals[i] += diff * group.count(code)
            last = _answer(kind, groups, totals)
        answers.append(last)
    return tuple(answers)


def _indexed_update(histograms, totals, code, diff):
    for i, hist in enumerate(histograms):
        totals[i] += diff * hist.get(code, 0)


def strong(payload):
    """Build a frequency index at the first change, then only look up counts."""
    kind, groups, original, edits = payload
    table = bytearray(original)
    totals = _initial(kind, groups, table)
    last = _answer(kind, groups, totals)
    answers = [last]
    histograms = None
    for code, value in edits:
        diff = value - table[code]
        if diff:
            table[code] = value
            if histograms is None:
                histograms = tuple(Counter(group) for group in groups)
            _indexed_update(histograms, totals, code, diff)
            last = _answer(kind, groups, totals)
        answers.append(last)
    return tuple(answers)


def optimized(payload):
    """Discover sparse columns on demand and promote on sufficiently wide use."""
    kind, groups, original, edits = payload
    table = bytearray(original)
    totals = _initial(kind, groups, table)
    last = _answer(kind, groups, totals)
    answers = [last]
    columns = {}
    histograms = None
    for code, value in edits:
        diff = value - table[code]
        if diff:
            table[code] = value
            if histograms is None:
                column = columns.get(code)
                if column is None:
                    if len(columns) == SCAN_LIMIT:
                        columns.clear()
                        histograms = tuple(Counter(group) for group in groups)
                    else:
                        column = tuple((i, count) for i, group in enumerate(groups)
                                       if (count := group.count(code)))
                        columns[code] = column
            if histograms is None:
                if not column:
                    answers.append(last)
                    continue
                for i, count in column:
                    totals[i] += diff * count
            else:
                _indexed_update(histograms, totals, code, diff)
            last = _answer(kind, groups, totals)
        answers.append(last)
    return tuple(answers)


def label():
    return (
        "Live palette edits on an indexed image thumbnail",
        "Aligned archive offsets after record size changes",
        "Service rankings while tuning log filters",
        "Service rankings with a different rule changed on every update",
    )


def cases(seed):
    """Build only raw groups, a live lookup table and an ordered edit stream."""
    draw = Random(seed).random

    def codes(amount):
        pool = list(range(256))
        return tuple(pool.pop(int(draw() * len(pool))) for _ in range(amount))

    def block(n, frequent, alphabet=256):
        # One locally common code within a band of the source alphabet.
        low = frequent // alphabet * alphabet
        raw = bytearray(low + int(draw() * alphabet) for _ in range(n))
        raw[::19] = bytes([frequent]) * ((n + 18) // 19)
        return bytes(raw)

    # Tiles use different subpalettes. A swatch need not affect every tile.
    colors = tuple(64 * i + int(draw() * 64) for i in range(4))
    tiles = tuple(block(2048, colors[i % len(colors)], 64) for i in range(16))
    palette = bytes(int(draw() * 256) for _ in range(256))
    current = bytearray(palette)
    paints = []
    for step in range(40):
        code = colors[step % len(colors)]
        current[code] = (current[code] + 64 + int(draw() * 128)) % 256
        paints.append((code, current[code]))

    tags = codes(5)
    sections = tuple(block(2048 + int(draw() * 1024), tags[i % len(tags)]) for i in range(9))
    sizes = bytes(1 + int(draw() * 24) for _ in range(256))
    current = bytearray(sizes)
    revisions = []
    for step in range(40):
        code = tags[step % len(tags)]
        current[code] = 1 + (current[code] + int(draw() * 8)) % 24
        revisions.append((code, current[code]))

    def service_trial(keys, groups, width, steps):
        traces = tuple(block(width, keys[i % len(keys)]) for i in range(groups))
        selected = bytes(int(draw() < 0.25) for _ in range(256))
        now = bytearray(selected)
        changes = []
        for step in steps:
            code = keys[step]
            now[code] ^= 1
            changes.append((code, now[code]))
        return "services", traces, selected, tuple(changes)

    # Traverse combinations of six switches by changing one at a time.
    switches = ((i & -i).bit_length() - 1 for i in range(1, 49))
    return {
        "first": ("image", tiles, palette, tuple(paints)),
        "second": ("archive", sections, sizes, tuple(revisions)),
        "third": service_trial(codes(6), 12, 2048, switches),
        "adverse": service_trial(codes(80), 8, 768, range(80)),
    }
