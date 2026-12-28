"""Track average handling seconds per unit in fixed warehouse order batches."""

from collections import Counter
from random import Random


def label():
    return (
        "Mean packing seconds per item as handling estimates are revised",
        "Two packaging changes on small pilot orders",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def wave():
        # A line contains one or more units packed the same way.
        units = bytearray()
        for _ in range(24 + pick(48)):
            # Lower format numbers occur more often across all waves.
            rank = pick(256)
            category = rank * rank // 1024
            quantity = 1 + pick(4) if pick(3) == 0 else 1
            units.extend(bytes([category]) * quantity)
        return bytes(units)

    seconds = bytes(20 + pick(101) for _ in range(256))
    waves = tuple(wave() for _ in range(16))
    revisions = []
    current = bytearray(seconds)
    for _ in range(20):
        # An observation samples one wave, then a unit within that wave.
        sample = waves[pick(len(waves))]
        code = sample[pick(len(sample))]
        current[code] = min(255, max(1, current[code] + pick(13) - 6))
        revisions.append((code, current[code]))

    # The pilot covers eight formats and one small order per outlet.
    orders = tuple(bytes(pick(8) for _ in range(2 + pick(7))) for _ in range(40))
    sleeve = pick(8)
    insert = (sleeve + 1 + pick(7)) % 8
    changes = ((sleeve, seconds[sleeve] + 1 + pick(6)),
               (insert, seconds[insert] - 1 - pick(6)))
    return {
        "ordinary": ("image", waves, seconds, tuple(revisions)),
        "adverse": ("image", orders, seconds, changes),
    }


def special(payload):
    """Index formats by the waves that use them and update those means only."""
    _, groups, original, edits = payload
    table = bytearray(original)
    affected = [[] for _ in range(256)]
    totals = []
    display = bytearray(len(groups))

    for i, units in enumerate(groups):
        n = len(units)
        # Carry the fixed half-up rounding bias with the unrounded total.
        total = n // 2
        for code, quantity in Counter(units).items():
            affected[code].append((i, quantity, n))
            total += quantity * table[code]
        totals.append(total)
        display[i] = total // n

    snapshot = bytes(display)
    replies = [snapshot]
    for code, value in edits:
        difference = value - table[code]
        table[code] = value
        if difference and affected[code]:
            for i, quantity, n in affected[code]:
                totals[i] += difference * quantity
                display[i] = totals[i] // n
            snapshot = bytes(display)
        replies.append(snapshot)
    return tuple(replies)
