"""How many marginal note lines still need space after a layout pass?"""

from random import Random


_LABEL = "Pending margin notes after pagination"
_LIMIT = 24
# Typical new lines and usable margin rows for prose, tables and illustrations.
_SECTIONS = ((4, 7), (9, 7), (5, 4))


def _table():
    rows = []
    for new in range(16):
        for slots in range(16):
            rows.append(bytes(min(_LIMIT, max(0, pending + new - slots))
                              for pending in range(_LIMIT + 1)))
    return tuple(rows)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return rng.getrandbits(32) % n

    histories = []
    for _ in range(48):
        # A range can begin partway through a volume with notes carried in.
        initial = 0 if pick(4) == 0 else pick(_LIMIT + 1)
        pages = 16 * (22 + pick(19))
        density = pick(3) - 1
        codes = bytearray()
        while pages:
            length = min(pages, 4 + pick(17))
            notes, margin = _SECTIONS[pick(len(_SECTIONS))]
            for _ in range(2 * length):
                new = notes + density + pick(7) - 3
                slots = margin + pick(5) - 2
                codes.append((new << 4) | slots)
            pages -= length
        histories.append((initial, bytes(codes)))
    return {_LABEL: (_table(), tuple(histories))}


def _pending(initial, events, changes, limit):
    # The suffix maps x to x + total clipped to [high, limit + low].
    # low and high include the sum of the empty suffix, zero.
    total = low = high = 0
    for code in reversed(events):
        total += changes[code]
        if total > high:
            if total >= limit + low:
                return limit + low
            high = total
        elif total < low:
            if total <= high - limit:
                return high
            low = total
    return min(limit + low, max(high, initial + total))


def special(label, table, histories):
    """Find each final queue size from the signed changes of this table."""
    if not histories:
        return ()
    limit = len(table[0]) - 1
    # For a clipped shift d the two endpoint values sum to limit + d.
    changes = [row[0] + row[-1] - limit for row in table]
    return tuple(_pending(start, events, changes, limit) for start, events in histories)
