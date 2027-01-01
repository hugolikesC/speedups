"""Sum an exhibit tour using a single moving checkpoint."""


def total(n, start, links, changes):
    """Count replays without storing the tour or indexing unrelated galleries.

    Blocks of 1, 2, 4, ... plays start after 0, 1, 3, ... stops. Once a
    block begins inside the circuit and spans its length, the first return
    to the block's start gives both the period and its signed time change.
    This also detects a single repeating installation. Work is linear in
    the reachable stops at worst, with constant auxiliary space.
    """
    seconds = 0
    stop = start
    width = 1
    while n:
        anchor = stop
        before = seconds
        block = min(n, width)
        for played in range(1, block + 1):
            seconds += changes[stop]
            stop = links[stop]
            if stop == anchor:
                # n still includes the circuit just measured.
                laps, tail = divmod(n, played)
                seconds = before + laps * (seconds - before)
                for _ in range(tail):
                    seconds += changes[stop]
                    stop = links[stop]
                return seconds
        n -= block
        width *= 2
    return seconds
