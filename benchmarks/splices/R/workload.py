"""Count completed records in successive exports of a file backup report."""

from random import Random


_OUTCOMES = (b"copied", b"unchanged", b"checksum mismatch", b"retry scheduled")


def scan(data):
    return data.count(b"\n")


def merge(left, right):
    return left + right


class _Report:
    __slots__ = ("_buf", "_total")

    def __init__(self, initial):
        self._buf = initial
        self._total = initial.count(b"\n")

    def value(self):
        return self._total

    def replace(self, start, stop, data):
        buf = self._buf
        if start == 0 and stop == len(buf):
            # A complete export already is an immutable, contiguous buffer.
            self._buf = data
            self._total = data.count(b"\n")
        elif start != stop or data:
            removed = stop - start
            rebuild = removed > len(buf) - removed
            if not rebuild:
                self._total += data.count(b"\n") - buf.count(b"\n", start, stop)

            if rebuild or isinstance(buf, bytes):
                # Copy only surviving ranges into one mutable buffer.
                view = memoryview(buf)
                self._buf = bytearray().join((view[:start], data, view[stop:]))
                if rebuild:
                    self._total = self._buf.count(b"\n")
            else:
                buf[start:stop] = data
        return self._total


def special(initial, scan, merge):
    """Specialize directly for LF counts, independent of the callback objects."""
    return _Report(initial)


def _rows(run, draw):
    count = 2000 + int(draw() * 1000)
    return [
        b"run-%02d\tfile-%05d\t%s\n"
        % (run, i, _OUTCOMES[int(draw() * len(_OUTCOMES))])
        for i in range(1, count + 1)
    ]


def _interrupt(rows, draw, missing):
    """Introduce two export problems and return their ordered corrections."""
    half = len(rows) // 2
    first = int(draw() * half)
    later = half + int(draw() * (len(rows) - half))
    # The first correction restores the original offset of the later row.
    start = sum(map(len, rows[:first]))
    offset = sum(map(len, rows[:later]))
    record = rows[first]
    if missing:
        rows[first] = b""
        repair = (start, start, record)
    else:
        rows[first] = record + record
        repair = (start, start + len(record), b"")

    final = rows[later]
    pending = final.rsplit(b"\t", 1)[0] + b"\tawaiting confirmation\n"
    rows[later] = pending
    return [repair, (offset, offset + len(pending), final)]


def cases(seed: int):
    draw = Random(seed).random
    initial = b"".join(_rows(0, draw))
    size = len(initial)
    edits = []
    for group in range(10):
        interrupted = int(draw() * 6)
        for slot in range(6):
            rows = _rows(6 * group + slot + 1, draw)
            patches = []
            if slot == interrupted:
                patches = _interrupt(rows, draw, missing=(group % 2 == 0))
            snapshot = b"".join(rows)
            edits.append((0, size, snapshot))
            size = len(snapshot)
            for start, stop, data in patches:
                edits.append((start, stop, data))
                size += len(data) - (stop - start)
    return {"backup-exports": (initial, scan, merge, edits)}
