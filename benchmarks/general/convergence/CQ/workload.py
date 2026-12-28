"""Recover the final eight pixels of each independent monochrome tile row."""

from random import Random


_LABEL = "Monochrome tile rows after raster edits"


def _commands():
    # Bit 7 is the left edge. Each interval has ink, erase and XOR commands.
    rows = []
    codes = {}
    for left in range(8):
        for stop in range(left + 1, 9):
            mask = ((1 << (stop - left)) - 1) << (8 - stop)
            codes[left, stop] = len(rows)
            rows.append(bytes(x | mask for x in range(256)))
            rows.append(bytes(x & ~mask for x in range(256)))
            rows.append(bytes(x ^ mask for x in range(256)))
    rows.append(bytes(int(f"{x:08b}"[::-1], 2) for x in range(256)))
    return tuple(rows), codes


def cases(seed):
    table, codes = _commands()
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    histories = []
    for _ in range(80):
        initial = pick(256)
        events = bytearray()
        for _ in range(36 + pick(12)):
            # A burst of delta updates or strokes of one solid color.
            tool = (2, 2, 2, 0, 1)[pick(5)]
            cursor = pick(8)
            for _ in range(12 + pick(11)):
                left = max(0, cursor - pick(2))
                stop = min(8, cursor + 1 + pick(3))
                events.append(codes[left, stop] + tool)
                cursor = min(7, max(0, cursor + pick(5) - 2))

            # Occasional whole-row repaint or horizontal reflection.
            action = pick(32)
            if action == 0:
                events.append(codes[0, 8] + pick(2))
            elif action == 1:
                events.append(len(table) - 1)
        histories.append((initial, bytes(events)))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Compose suffix operations backwards, tracking surviving input pixels."""
    flip = len(table) - 1
    reverse = table[flip]
    # For each non-reflection map T, T(x) = (x & keep) ^ offset.
    rules = [(row[0] ^ row[255], row[0]) for row in table[:-1]]
    results = []
    for initial, events in histories:
        live, bits, mirrored = 255, 0, False
        for event in reversed(events):
            if event == flip:
                live = reverse[live]
                bits = reverse[bits]
                mirrored = not mirrored
            else:
                keep, offset = rules[event]
                bits ^= offset & live
                live &= keep
                if not live:
                    break
        value = (initial & live) ^ bits
        results.append(reverse[value] if mirrored else value)
    return tuple(results)
