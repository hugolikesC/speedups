"""Standby forecasts for an ordered board of park attractions."""

from functools import cache
from random import Random


def label():
    return "Attraction standby forecasts"


def _pack(ahead, first, blocks, later):
    return ahead | (first << 12) | (blocks << 20) | (later << 24)


def score(item):
    """Seconds until a guest joining now gets a seat, or -1 if unavailable."""
    rank = (item & 4095) + 1
    first = (item >> 12) & 255
    blocks = (item >> 20) & 15
    early_seats = blocks * first
    if rank <= early_seats:
        return (300 * rank + first - 1) // first
    later = item >> 24
    if later == 0:
        return -1
    return blocks * 300 + (300 * (rank - early_seats) + later - 1) // later


def post(value):
    """Round seconds up to a five-minute board slot, capped at two hours."""
    return -1 if value < 0 else min(120, 5 * ((value + 299) // 300))


def _slot(item):
    ahead = item & 4095
    first = (item >> 12) & 255
    blocks = (item >> 20) & 15
    remaining = ahead - blocks * first
    if remaining < 0:
        # The early portion lasts at most 15 slots.
        return 5 * (1 + ahead // first)
    later = item >> 24
    if not later:
        return -1
    complete = blocks + remaining // later
    return 120 if complete >= 23 else 5 * (1 + complete)


def special(payload):
    """Cache final slots per record, sampling reuse again after fresh batches."""
    _, frames = payload
    lookup = cache(_slot)
    replies = []
    previous = None
    pause = misses = 0
    for _, items in frames:
        if items == previous:
            answer = replies[-1]
        elif pause:
            answer = tuple(map(_slot, items))
            pause -= 1
        else:
            answer = tuple(map(lookup, items))
            total = lookup.cache_info().misses
            if previous is not None and 4 * (total - misses) >= 3 * len(items):
                pause = 3
            misses = total
        replies.append(answer)
        previous = items
    return tuple(replies)


def _report(rng, capacity, ahead, live):
    # Temporary disruptions, final admissions and expected changes of crew.
    event = rng.randrange(32)
    if event == 0:
        first, blocks, later = 0, 0, 0
    elif event == 1:
        first, blocks, later = 0, rng.randint(1, 6), capacity
    elif event == 2:
        first, blocks, later = capacity, rng.randint(1, 8), 0
    else:
        spread = capacity // 4
        first = capacity + rng.randint(-spread, spread) if live else capacity
        if live or event < 11:
            blocks = rng.randint(1, 6)
            later = capacity + rng.randint(-spread, spread)
        else:
            blocks, later = 0, first
    return capacity, ahead, _pack(ahead, first, blocks, later)


def _new(rng, live):
    capacity = rng.choice((12, 18, 24, 30, 36, 45, 60, 75, 90, 120, 150))
    ahead = rng.randrange(1 + capacity * rng.randint(1, 16))
    return _report(rng, capacity, ahead, live)


def _stream(rng, live):
    lines = [_new(rng, live) for _ in range(128)]
    frames = []
    for tick in range(36):
        if tick:
            if tick in (5, 18, 26):
                start = rng.randrange(len(lines) + 1)
                lines[start:start] = [_new(rng, live) for _ in range(4)]
            if tick in (12, 28):
                start = rng.randrange(len(lines) - 2)
                del lines[start:start + 3]
            if tick in (7, 15, 24, 31):
                cut = rng.randrange(1, len(lines))
                lines = lines[cut:] + lines[:cut]

            if live:
                updates = range(len(lines))
            else:
                count = 0 if tick % 9 == 0 else rng.randint(5, 14)
                updates = rng.sample(range(len(lines)), count)
            for i in updates:
                capacity, ahead, _ = lines[i]
                swing = capacity // 2
                ahead = max(0, min(4095, ahead + rng.randint(-swing, swing)))
                lines[i] = _report(rng, capacity, ahead, live)
        frames.append(((), tuple(record for _, _, record in lines)))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}
