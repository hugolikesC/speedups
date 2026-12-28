"""Summarize consecutive late stops on a transit departure board."""

from random import Random


_NAME = "Late stop streaks on transit departure boards"
# Each byte is a delay in ten-second units. 255 separates trips.
_FLAGS = b" " * 30 + b"L" * 225 + b" "


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def new_trip():
        delay = draw(36)
        stops = bytearray()
        for _ in range(30 + draw(27)):
            change = draw(7) - 4
            if draw(11) == 0:
                change += 6 + draw(10)
            delay = min(254, max(0, delay + change))
            stops.append(delay)
        return bytes(stops)

    def revise(trip):
        change = draw(13) - 6
        return bytes(min(254, max(0, delay + change)) for delay in trip)

    snapshots = []
    for _ in range(5):
        # Switch service areas. Each board gets four successive forecasts.
        trips = []
        for poll in range(4):
            if poll:
                expired = len(trips) * (35 + draw(21)) // 100
                trips = [revise(trip) for trip in trips[expired:]]
            target = 192 + draw(65)
            while len(trips) < target:
                trips.append(new_trip())
            snapshots.append(b"\xff".join(trips) + b"\xff")
    return {_NAME: tuple(snapshots)}


def scan(data):
    """Return bytes, stops, late stops, longest run, first offset, leading, trailing."""
    n = len(data)
    flags = data.translate(_FLAGS)
    head = flags.find(b" ")
    if head < 0:
        return n, n, n, n, 0 if n else -1, n, n
    tail = n - 1 - flags.rfind(b" ")
    # Every word contains only L, so lexicographic order agrees with length.
    longest = max(flags.split(), default=b"")
    offset = flags.find(longest) if longest else -1
    return (n, n - data.count(255), flags.count(b"L"), len(longest),
            offset, head, tail)


def merge(a, b):
    """Combine adjacent summaries in byte order, including a possible split trip."""
    n, stops, late, best, offset, head, tail = a
    m, more, delayed, right_best, right_offset, lead, trail = b
    # Candidates occur in chronological order. Strict comparison keeps ties.
    if tail + lead > best:
        best, offset = tail + lead, n - tail
    if right_best > best:
        best, offset = right_best, n + right_offset
    return (n + m, stops + more, late + delayed, best, offset,
            n + lead if head == n else head,
            m + tail if trail == m else trail)


def special():
    return _Board()


class _Board:
    __slots__ = ()

    def apply(self, data):
        n = len(data)
        flags = data.translate(_FLAGS)
        head = flags.find(b" ")
        if head < 0:
            return n, n, n, n, 0 if n else -1, n, n

        # Start after a break. Search only for a run long enough to improve
        # the current record, then extend it to the next break or input end.
        best, offset = head, 0 if head else -1
        cursor = head + 1
        while cursor + best < n:
            left = flags.find(b"L" * (best + 1), cursor)
            if left < 0:
                break
            offset = left
            end = flags.find(b" ", left + best + 1)
            if end < 0:
                best = n - left
                break
            best = end - left
            cursor = end + 1
        return (n, n - data.count(255), flags.count(b"L"), best, offset,
                head, n - 1 - flags.rfind(b" "))
