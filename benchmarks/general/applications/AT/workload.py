"""Support desk outcome counts over successive complete log snapshots."""

from random import Random


_OPEN = b"\tOPEN\n"
_DONE = b"\tDONE\n"
_CALL = b"\tCALL\n"
_LEFT = b"\tLEFT\n"


def _counts(data):
    count = data.count
    return count(_OPEN), count(_DONE), count(_CALL), count(_LEFT)


def scan(data):
    """Tally complete six-byte status markers and keep five bytes at each end."""
    return _counts(data) + (data[:5], data[-5:])


def merge(a, b):
    # Each half of the join is too short for a whole marker on its own.
    x, y, z, w = _counts(a[5] + b[4])
    return (a[0] + b[0] + x, a[1] + b[1] + y,
            a[2] + b[2] + z, a[3] + b[3] + w,
            (a[4] + b[4])[:5], (a[5] + b[5])[-5:])


class _Tally:
    __slots__ = ("middle", "start", "totals")

    def __init__(self):
        self.middle = b""
        self.start = 0
        self.totals = ()

    def apply(self, data):
        n = len(data)
        if n < 512:
            self.middle = b""
            return scan(data)

        block = self.middle
        start = self.start
        if block and not data.startswith(block, start):
            # An inserted record may have shifted the entire middle.
            start = data.find(block[:32])
            if start < 0 or not data.startswith(block, start):
                block = b""
        if not block:
            start = n // 5
            block = data[start:n - start]
            self.middle = block
            self.totals = _counts(block)
        self.start = start

        # Count markers starting before the block or ending after the block.
        stop = start + 5
        right = start + len(block) - 5
        a, b, c, d = self.totals
        count = data.count
        return (a + count(_OPEN, 0, stop) + count(_OPEN, right),
                b + count(_DONE, 0, stop) + count(_DONE, right),
                c + count(_CALL, 0, stop) + count(_CALL, right),
                d + count(_LEFT, 0, stop) + count(_LEFT, right),
                data[:5], data[-5:])


def special():
    return _Tally()


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    snapshots = []
    for _ in range(3):
        snapshots.append(b"")  # New reporting day.
        size = 720 + draw(361)
        records = []
        batches = [[] for _ in range(10)]
        correction = size // 3 + draw(size // 3)
        for i in range(size):
            # One contact in each successive interval of a ten-hour shift.
            offset = (i * 36000 + draw(36000)) // size
            hour, seconds = divmod(offset, 3600)
            minute, second = divmod(seconds, 60)
            stamp = f"{hour + 8:02d}{minute:02d}{second:02d}".encode("ascii")
            channel = (b"chat", b"voice")[draw(2)]
            subject = (b"setup", b"order", b"repair", b"return")[draw(4)]
            prefix = b"\t".join((stamp, channel, subject))
            outcome = (_DONE, _DONE, _DONE, _CALL, _LEFT)[draw(5)]
            if i == correction:
                records.append(prefix + _OPEN)
                batches[draw(10)].append((i, prefix + outcome))
            elif hour in (0, 9) and draw(4):
                # Some handover reports arrive late, others start unresolved.
                records.append(b"" if draw(5) == 0 else prefix + _OPEN)
                batches[draw(10)].append((i, prefix + outcome))
            else:
                records.append(prefix + outcome)

        snapshots.append(b"".join(records))
        partial = draw(9)
        for j, changes in enumerate(batches):
            for index, record in changes:
                records[index] = record
            data = b"".join(records)
            if j == partial:
                # A poll can catch the export during its last write.
                data = data[:-(1 + draw(5))]
            snapshots.append(data)
    return {"Support desk outcomes during shift handovers": tuple(snapshots)}
