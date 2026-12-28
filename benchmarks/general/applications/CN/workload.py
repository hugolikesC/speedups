"""Platform flow summaries for a dashboard receiving complete snapshots."""

from random import Random


_NAME = "Platform passenger balance across service shifts"
_MINUTE = 12  # six pairs of counters
_HOUR = 60 * _MINUTE
_EMPTY = (0, 0, 0, 0, 0, 0, 0)


def scan(data):
    """Return length, entries, boardings, low and high with first prefix lengths."""
    arrivals = data[::2]
    departures = data[1::2]
    entered = boarded = low = high = low_at = high_at = first = 0

    # A train reports all boardings when its doors close. Between reports
    # the balance can only rise. A final zero flushes the remaining entries.
    for count in departures.replace(b"\0", b"") + b"\0":
        stop = departures.index(count, first) + 1 if count else len(arrivals)
        group = arrivals[first:stop]
        entered += sum(group)
        peak = entered - boarded
        if peak > high:
            high = peak
            # The last positive arrival first attained this peak.
            high_at = 2 * (first + len(group.rstrip(b"\0"))) - 1
        boarded += count
        balance = entered - boarded
        if balance < low:
            low, low_at = balance, 2 * stop
        first = stop
    return len(data), entered, boarded, low, low_at, high, high_at


def merge(a, b):
    """Append summaries, handling a boundary inside a counter pair."""
    n, entries, boards, low, low_at, high, high_at = a
    m, more_in, more_out, bottom, bottom_at, top, top_at = b
    if n & 1:
        more_in, more_out = more_out, more_in
        bottom, top = -top, -bottom
        bottom_at, top_at = top_at, bottom_at
    base = entries - boards
    if base + bottom < low:
        low, low_at = base + bottom, n + bottom_at
    if base + top > high:
        high, high_at = base + top, n + top_at
    return n + m, entries + more_in, boards + more_out, low, low_at, high, high_at


class _Dashboard:
    def __init__(self):
        self.previous = b""
        self.phase = 0
        self.pages = {}
        self.result = _EMPTY

    def apply(self, data):
        if data == self.previous:
            return self.result

        # Rolling views may discard an arbitrary number of complete intervals.
        # A ten-minute sample only suggests where to put the hour boundaries.
        phase = self.phase
        if len(data) >= _HOUR:
            offset = self.previous.find(data[:10 * _MINUTE])
            if offset >= 0 and offset % 2 == 0:
                phase = (phase - offset) % _HOUR

        pages = {}
        answer = _EMPTY
        start, end = 0, phase or _HOUR
        while start < len(data):
            page = data[start:end]
            summary = self.pages.get(page)
            if summary is None:
                summary = scan(page)
            pages[page] = summary
            answer = merge(answer, summary)
            start, end = end, end + _HOUR

        self.pages = pages
        self.previous = data
        self.phase = phase
        self.result = answer
        return answer


def special():
    return _Dashboard()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def service(morning, evening):
        # Hours, mean entries per ten seconds, nominal train spacing in ticks.
        periods = ((2, 1, 48), (3, morning, 24), (6, 2, 38),
                   (4, evening, 24), (3, 1, 48))
        log = bytearray()
        waiting = 0
        until_train = 1 + pick(48)
        for hours, rate, spacing in periods:
            for _ in range(hours * 360):
                entries = pick(rate + 1) + pick(rate + 1)
                waiting += entries
                boarding = 0
                until_train -= 1
                if not until_train:
                    boarding = min(waiting, 120 + pick(90))
                    waiting -= boarding
                    until_train = spacing - 3 + pick(7)
                    if pick(16) == 0:
                        until_train += spacing // 2
                log.extend((entries, boarding))
        return log

    def reconcile(log, end, changes):
        # Move a late entry count one tick forward, never across a departure.
        for _ in range(changes):
            p = 2 * pick(end // 2 - 1)
            if log[p] and not log[p + 1]:
                log[p] -= 1
                log[p + 2] += 1

    inbound = service(5, 3)
    outbound = service(3, 5)
    snapshots = []
    end = 4 * _HOUR
    for _ in range(8):
        end += (4 + pick(9)) * _MINUTE
        snapshots.append(bytes(inbound[:end - pick(2)]))
    for _ in range(4):
        reconcile(inbound, end, 3 + pick(6))
        snapshots.append(bytes(inbound[:end]))

    end = 11 * _HOUR
    for _ in range(8):
        end += (5 + pick(11)) * _MINUTE
        snapshots.append(bytes(inbound[end - 8 * _HOUR:end]))

    end = 12 * _HOUR
    for _ in range(8):
        end += (1 + pick(7)) * _MINUTE
        snapshots.append(bytes(outbound[:end - pick(2)]))
    snapshots.append(bytes(outbound))
    for _ in range(5):
        reconcile(outbound, len(outbound), 12 + pick(9))
        snapshots.append(bytes(outbound))

    return {_NAME: tuple(snapshots)}
