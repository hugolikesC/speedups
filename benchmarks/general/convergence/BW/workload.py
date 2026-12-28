"""Reconcile balances for shared copy-room accounts from their page requests."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    balances = range(201)
    table = (bytes(min(200, b + 50) for b in balances),) + tuple(
        bytes(max(0, b - sheets) for b in balances) for sheets in range(1, 33)
    )

    # Cover both ends and sample the interior by opening-balance band.
    starts = [0, 1, 2, 198, 199, 200]
    for i in range(90):
        low = 3 + 195 * i // 90
        high = 3 + 195 * (i + 1) // 90
        starts.append(low + pick(high - low))
    for i in range(len(starts) - 1, 0, -1):
        j = pick(i + 1)
        starts[i], starts[j] = starts[j], starts[i]

    histories = []
    for opening in starts:
        jobs_per_day = 6 + pick(12)
        events = bytearray()
        for _ in range(10 + pick(3)):
            # A deadline day draws extra requests. Some weeks have a closure.
            days = list(range(5))
            if pick(4) == 0:
                days.pop(pick(5))
            busy = days[pick(len(days))]
            days.extend((busy, busy))
            counts = [0] * 5
            for _ in range(5 * jobs_per_day + pick(11)):
                counts[days[pick(len(days))]] += 1
            for count in counts:
                events.append(0)
                for _ in range(count):
                    job = pick(20)
                    if job < 14:
                        sheets = 1 + pick(4)
                    elif job < 19:
                        sheets = 5 + pick(8)
                    else:
                        sheets = 13 + pick(20)
                    events.append(sheets)
        histories.append((opening, bytes(events)))
    return {'shared-print-quota': (table, tuple(histories))}


def _balance(opening, events, limit, grant):
    # The processed suffix maps x to clamp(x + shift, low, high).
    shift = low = 0
    high = limit
    end = len(events)
    while end:
        # Every nonzero request consumes at least one unit when available.
        cut = events.rfind(b'\0', end - limit if end > limit else 0, end)
        if cut < 0 and end >= limit:
            return low

        # Prepending withdrawals can only lower the upper endpoint.
        shift -= sum(events[cut + 1:end])
        upper = limit + shift
        if upper <= low:
            return low
        if upper < high:
            high = upper
        if cut < 0:
            break

        # Prepending a credit can only raise the lower endpoint.
        shift += grant
        if shift >= high:
            return high
        if shift > low:
            low = shift
        end = cut

    return min(high, max(low, opening + shift))


def special(label, table, histories):
    limit = len(table[0]) - 1
    grant = table[0][0]
    return tuple(_balance(start, events, limit, grant) for start, events in histories)
