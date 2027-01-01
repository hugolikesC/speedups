"""Find adjacent orders by shifting a calendar bitmap for each part.

Each block covers 2,048 days plus the first day of the next block. This
overlap preserves pairs across boundaries and keeps the integers small
even if two orders are years apart. Repeated lines set the same bit.
"""

from collections import defaultdict


def total(days, parts):
    width = 2048
    extra_day = 1 << width
    blocks = defaultdict(dict)
    for day, part in zip(days, parts):
        block, offset = divmod(day, width)
        calendar = blocks[block]
        calendar[part] = calendar.get(part, 0) | (1 << offset)
        if offset == 0:
            previous = blocks[block - 1]
            previous[part] = previous.get(part, 0) | extra_day

    pairs = set()
    for calendar in blocks.values():
        if len(calendar) < 2:
            continue
        lookup = calendar.get
        for part, dates in calendar.items():
            adjacent = (dates << 1) | (dates >> 1)
            # Test only larger variants of this category, in both date orders.
            next_category = part + 10 - part % 10
            for other in range(part + 1, next_category):
                if adjacent & lookup(other, 0):
                    pairs.add((part, other))
    return len(pairs)
