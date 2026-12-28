"""Compact absolute occupancy updates for remote warehouse displays."""

from random import Random


_FULL = (1 << 128) - 1


def label():
    return (
        "Catch up bin displays at the end of each warehouse dispatch round",
        "Refresh individual displays from a feed with frequent rack snapshots",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def feed(count, snapshots):
        occupied = 0
        rows = []
        for seq in range(1, count + 1):
            slot = pick(128)
            bit = 1 << slot
            occupied ^= bit
            if snapshots and seq % 8 == 0:
                mask = _FULL
            elif pick(5) == 0:
                mask = 65535 << ((slot // 16) * 16)
            else:
                mask = bit
            rows.append((mask, occupied & mask))
        return tuple(rows)

    # Displays can miss a round or receive a partial live stream between
    # rounds. Once a catch-up completes, that display is current again.
    acknowledged = [0] * 10
    queued = []
    end = 0
    for _ in range(6):
        end += 48 + pick(17)
        for client, cursor in enumerate(acknowledged):
            if pick(5) == 0:
                continue
            if pick(3):
                cursor += pick(end - cursor + 1)
            queued.append((cursor, end))
            acknowledged[client] = end
    ordinary = feed(end, False)

    # A second controller publishes periodic snapshots. Its displays poll
    # independently as they reconnect, without waiting for a dispatch round.
    polls = []
    stop = 0
    while stop < end:
        stop = min(end, stop + 3 + pick(5))
        lag = 1 + pick(min(stop, 60))
        polls.append((stop - lag, stop))
    adverse = feed(end, True)
    return {
        "ordinary": ("paint", ordinary, tuple(queued)),
        "adverse": ("paint", adverse, tuple(polls)),
    }


def _prepend(rows, start, stop, covered=0, occupied=0):
    for j in range(stop - 1, start - 1, -1):
        mask, bits = rows[j]
        fresh = mask & ~covered
        occupied |= bits & fresh
        covered |= mask
        if covered == _FULL:
            break
    return covered, occupied


def special(payload):
    """Share suffixes within each consecutive batch with a common cutoff."""
    _, rows, spans = payload
    n = len(spans)
    answers = [None] * n
    first = 0
    while first < n:
        start, cutoff = spans[first]
        stop = first + 1
        while stop < n and spans[stop][1] == cutoff:
            stop += 1
        if stop == first + 1:
            if start < cutoff:
                answers[first] = _prepend(rows, start, cutoff)
        else:
            cursor = cutoff
            patch = (0, 0)
            for i in sorted(range(first, stop), key=spans.__getitem__, reverse=True):
                start = spans[i][0]
                if start == cutoff:
                    continue
                if start < cursor and patch[0] != _FULL:
                    patch = _prepend(rows, start, cursor, patch[0], patch[1])
                    cursor = start
                answers[i] = patch
        first = stop
    return tuple(answers)
