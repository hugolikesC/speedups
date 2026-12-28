"""Count record starts while importing and repairing sensor captures."""
from random import Random


_RS = b"\x1e"
_READING = b'\x1e{"batch":%d,"seq":%d,"probe":%d,"centi_c":%d}\n'


def _capture(batch, draw):
    # Twelve probes sampled in rotation. Each JSON text starts with a raw RS.
    baseline = [1800 + draw(700) for _ in range(12)]
    records = []
    for i in range(900 + draw(301)):
        probe = i % len(baseline)
        reading = baseline[probe] + draw(21) - 10
        records.append(_READING % (batch, i + 1, probe + 1, reading))
    return records


def cases(seed: int):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    transitions = ((0,) * 256,)
    costs = (tuple(int(b == _RS[0]) for b in range(256)),)
    initial = b"".join(_capture(1, draw))
    size = len(initial)
    edits = []
    for batch in range(2, 73):
        rows = _capture(batch, draw)
        full = b"".join(rows)
        if batch % 18:
            edits.append((0, size, full))
        else:
            # A transfer retry repeated the first row, lost an interior row
            # and ended partway through the final row.
            gap = 1 + draw(len(rows) - 2)
            offset = sum(map(len, rows[:gap]))
            missing = rows[gap]
            keep = 1 + draw(len(rows[-1]) - 2)
            incoming = b"".join([
                rows[0], *rows[:gap], *rows[gap + 1:-1], rows[-1][:keep]
            ])
            edits.append((0, size, incoming))
            edits.append((len(incoming) - keep, len(incoming), rows[-1]))
            edits.append((0, len(rows[0]), b""))
            # Removing the duplicate restored the original insertion offset.
            edits.append((offset, offset, missing))
        size = len(full)
    return {"telemetry-imports": (initial, transitions, costs, edits)}


class _MarkerCount:
    def __init__(self, initial):
        self._doc = initial
        self._answer = (0, initial.count(_RS))

    def value(self):
        return self._answer

    def replace(self, start, stop, data):
        doc = self._doc
        removed = stop - start
        if removed == len(doc):
            # A whole import can use the caller's immutable bytes directly.
            self._doc = data
            self._answer = (0, data.count(_RS))
            return self._answer
        if not removed and not data:
            return self._answer

        # Count the smaller side of the cut, without copying either range.
        rebuild = removed > len(doc) - removed
        if rebuild:
            kept = doc.count(_RS, 0, start) + doc.count(_RS, stop)
        else:
            kept = self._answer[1] - doc.count(_RS, start, stop)

        if type(doc) is bytes or rebuild:
            # Materialize a mutable document only on the first local change
            # or when a large deletion would leave little of the old buffer.
            with memoryview(doc) as view:
                self._doc = bytearray().join((view[:start], data, view[stop:]))
        else:
            doc[start:stop] = data
        self._answer = (0, kept + data.count(_RS))
        return self._answer


def special(initial, transitions, costs):
    """Direct implementation of the single-state record-start table."""
    return _MarkerCount(initial)
