"""Success streaks in successive snapshots of an offline diagnostic log."""

from random import Random


_FAULTS = b"\x00" + b"\x01" * 255
_BLOCK = 2048
_EMPTY = (0, 0, 0, 0)


def scan(data):
    """Return length, leading successes, trailing successes and longest run."""
    if 0 not in data:
        return len(data), 0, 0, 0
    runs = data.translate(_FAULTS).split(b"\x01")
    # Every run contains only zero bytes, so lexicographic max is longest.
    return len(data), len(runs[0]), len(runs[-1]), len(max(runs))


def merge(left, right):
    n, head, tail, best = left
    m, first, last, longest = right
    return (n + m, head + first if head == n else head,
            tail + last if last == m else last, max(best, longest, tail + first))


class _RunCache:
    """Cache (raw block, local summary, cumulative summary) for one snapshot."""

    def __init__(self, scan, merge):
        self._scan = scan
        self._merge = merge
        self._blocks = []

    def apply(self, data):
        if len(data) < _BLOCK:
            self._blocks = []
            return self._scan(data)

        old = self._blocks
        i, j = 0, len(old)
        lo, hi = 0, len(data)
        while i < j and data.startswith(old[i][0], lo):
            lo += len(old[i][0])
            i += 1
        if i == j and lo == hi:
            return old[-1][2]
        while j > i and data.endswith(old[j - 1][0], lo, hi):
            j -= 1
            hi -= len(old[j][0])

        # Absorb a neighbor so even repeated tiny edits cannot fragment the log.
        if 0 < hi - lo < _BLOCK:
            if i:
                i -= 1
                lo -= len(old[i][0])
            else:
                hi += len(old[j][0])
                j += 1

        blocks = old[:i]
        total = blocks[-1][2] if blocks else _EMPTY
        while lo < hi:
            end = lo + _BLOCK if hi - lo >= 2 * _BLOCK else hi
            raw = data[lo:end]
            local = self._scan(raw)
            total = self._merge(total, local)
            blocks.append((raw, local, total))
            lo = end
        # A shifted suffix keeps its local runs but its prefix totals may change.
        for raw, local, _ in old[j:]:
            total = self._merge(total, local)
            blocks.append((raw, local, total))
        self._blocks = blocks
        return total


def special(scan, merge):
    return _RunCache(scan, merge)


def cases(seed):
    rng = Random(seed)

    def pick(limit):
        return int(rng.random() * limit)

    def readings(size):
        # Self-tests pass between bursts of a repeated diagnostic code.
        data = bytearray(size)
        pos = pick(96)
        while pos < size:
            width = min(size - pos, 1 + pick(6))
            data[pos:pos + width] = bytes([1 + pick(255)]) * width
            pos += width + pick(96)
        return data

    log = readings(19200 + pick(1025))
    documents = [bytes(log)]
    for batch in range(6):
        # Reclassify a test, discard a short segment and recover buffered tests.
        pos = pick(len(log))
        log[pos] = 0 if log[pos] else 1 + pick(255)
        documents.append(bytes(log))
        count = 1 + pick(64)
        pos = pick(len(log) - count + 1)
        del log[pos:pos + count]
        documents.append(bytes(log))
        pos = pick(len(log) + 1)
        log[pos:pos] = readings(count)
        documents.append(bytes(log))

        # Reconstruct a section from the recorder, once replacing the entire log.
        count = len(log) if batch == 3 else 3072 + pick(5121)
        pos = pick(len(log) - count + 1)
        log[pos:pos + count] = readings(count)
        documents.append(bytes(log))

        # Review the oldest batch before archiving it. A disputed fault splits
        # the verified interval, then removing that spurious test joins it again.
        retire = 2304 + pick(2305)
        width = 384 + pick(641)
        pos = pick(retire - width + 1)
        log[pos:pos + width] = bytes(width)
        documents.append(bytes(log))
        disputed = pos + width // 3 + pick(width // 3)
        log[disputed] = 1 + pick(255)
        documents.append(bytes(log))
        del log[disputed]
        documents.append(bytes(log))

        del log[:retire - 1]
        documents.append(bytes(log))
        log.extend(readings(retire))
        documents.append(bytes(log))

    return {"device-success-run": (scan, merge, documents)}
