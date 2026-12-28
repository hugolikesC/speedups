"""Upcoming programme badges for overlapping groups of television channels."""

from random import Random


def label():
    return "TV guide next start badges"


def _field(quarter, channel):
    return f"q{quarter}c{channel}"


def score(item, read):
    """Minutes to the first selected start within one hour, or 60 if absent."""
    first = item >> 8
    group = item & 255
    for step in range(4):
        earliest = 15
        pending = group
        while pending:
            bit = pending & -pending
            channel = bit.bit_length() - 1
            minute = read(_field(first + step, channel))
            if minute == 0:
                return 15 * step
            if 0 < minute < earliest:
                earliest = minute
            pending ^= bit
        if earliest < 15:
            return 15 * step + earliest
    return 60


def post(value):
    """Badge codes for now, soon, later this quarter, next quarter, later, absent."""
    if value == 0:
        return 0
    if value < 5:
        return 1
    if value < 15:
        return 2
    if value < 30:
        return 3
    if value < 60:
        return 4
    return 5


def special(payload):
    """Project the guide into channel masks and intersect them with each request."""
    initial, frames = payload
    binding = {_field(q, c): (q, 1 << c, ~(1 << c))
               for q in range(16) for c in range(8)}
    now = [0] * 16
    soon = [0] * 16
    present = [0] * 16

    def install(pairs):
        for field, minute in pairs:
            q, bit, clear = binding[field]
            now[q] = now[q] | bit if minute == 0 else now[q] & clear
            soon[q] = soon[q] | bit if 0 <= minute < 5 else soon[q] & clear
            present[q] = present[q] | bit if minute >= 0 else present[q] & clear

    install(initial)
    replies = []
    for changes, items in frames:
        install(changes)
        badges = []
        emit = badges.append
        for request in items:
            q = request >> 8
            # Each mask occupies only the low byte, so the high bits of the
            # request cannot participate in any intersection.
            emit(0 if request & now[q] else
                 1 if request & soon[q] else
                 2 if request & present[q] else
                 3 if request & present[q+1] else
                 4 if request & (present[q+2] | present[q+3]) else 5)
        replies.append(tuple(badges))
    return tuple(replies)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def choose(options):
        return options[pick(len(options))]

    # Gaps between new programmes in quarter hours, from short bulletins
    # to channels that show feature-length programmes.
    cadences = ((1, 1, 2), (1, 2, 2), (2, 2, 3), (2, 3, 4),
                (4, 5, 6), (6, 7, 8), (1, 3, 4), (3, 5, 6))

    def schedule(channel):
        gaps = cadences[channel]
        slots = [-1] * 16
        q = pick(choose(gaps))
        while q < 16:
            slots[q] = 0 if pick(5) < 3 else 1 + pick(14)
            q += choose(gaps)
        return slots

    def listing(grid):
        return tuple((_field(q, c), minute)
                     for c, slots in enumerate(grid) for q, minute in enumerate(slots))

    def correct(grid, tick):
        if tick % 6 == 0:
            return ()
        c = choose((0, 0, 1, 1, 2, 3, 4, 5, 6, 7))
        if tick % 7 == 0:
            grid[c] = schedule(c)
            return tuple((_field(q, c), v) for q, v in enumerate(grid[c]))

        slots = grid[c]
        q = choose([i for i, v in enumerate(slots) if v >= 0])
        drift = 1 + pick(7)
        minute = slots[q] + drift
        if minute >= 15:
            if q < 15 and slots[q+1] == -1:
                slots[q], slots[q+1] = -1, minute - 15
                return ((_field(q, c), -1), (_field(q+1, c), minute - 15))
            # A late correction would crowd the next listing. Move earlier.
            minute = slots[q] - drift
        slots[q] = minute
        return ((_field(q, c), minute),)

    def stream(regional):
        grid = [schedule(c) for c in range(8)]
        initial = listing(grid)
        frames = []
        presets = (7, 7, 7, 22, 22, 52, 112, 224, 73)
        for tick in range(32):
            if regional and tick:
                grid = [schedule(c) for c in range(8)]
                changes = listing(grid)
            else:
                changes = correct(grid, tick)
            requests = []
            for _ in range(128 + pick(65)):
                if regional:
                    q, group = pick(13), 1 + pick(255)
                else:
                    q = tick // 3 + pick(3) if pick(5) else pick(13)
                    group = choose(presets) if pick(5) else 1 + pick(255)
                requests.append((q << 8) | group)
            frames.append((changes, tuple(requests)))
        return initial, tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}
