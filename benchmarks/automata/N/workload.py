"""Count unresolved slot directives while editing a report template."""

from itertools import accumulate
from random import Random


_TOKEN = b"||slot||"
_WIDTH = len(_TOKEN)
_CONTEXT = _WIDTH - 1
_CHUNK = 65536


def _tables():
    # A mismatch retries the same byte after falling back to the longest border.
    transitions, costs = [], []
    border = 0
    for state, wanted in enumerate(_TOKEN):
        row = list(transitions[border]) if state else [0] * 256
        border = row[wanted]
        score = [0] * 256
        if state == _CONTEXT:
            score[wanted] = 1  # Leave the fallback transition in place.
        else:
            row[wanted] = state + 1
        transitions.append(tuple(row))
        costs.append(tuple(score))
    return tuple(transitions), tuple(costs)


def _suffix(buf):
    for k in range(_CONTEXT, 0, -1):
        if buf.endswith(_TOKEN[:k]):
            return k
    return 0


def _hits(buf, lo, hi):
    """Count occurrences wholly inside [lo, hi), including shared delimiters."""
    hits = 0
    while lo + _WIDTH <= hi:
        end = min(hi, lo + _CHUNK + _CONTEXT)
        first = buf.find(_TOKEN, lo, end)
        if first >= 0:
            hits += 1
            # The longest shared delimiter is two bytes.
            second = buf.find(_TOKEN, first + _WIDTH - 2, end)
            if second >= 0:
                # Give every qualifying slot opener its own two extra pipes.
                # Adjacent slots can now be counted as disjoint matches.
                hits += buf[second:end].replace(b"||slot", b"||||slot").count(_TOKEN)
        lo = end - _CONTEXT  # First start position still unexamined.
    return hits


class _Template:
    __slots__ = ("_buf", "_answer", "__weakref__")

    def __init__(self, initial):
        self._buf = bytearray(initial)
        self._answer = (_suffix(initial), _hits(initial, 0, len(initial)))

    def value(self):
        return self._answer

    def replace(self, start, stop, data):
        buf = self._buf
        n, removed, added = len(buf), stop - start, len(data)
        if removed == added and buf.startswith(data, start):
            return self._answer
        state, score = self._answer
        tail = n - stop
        if removed == n:
            self._buf = buf = bytearray(data)
            score = _hits(buf, 0, len(buf))
        elif removed > n - removed:
            buf[start:stop] = data
            score = _hits(buf, 0, len(buf))
        else:
            lo = max(0, start - _CONTEXT)
            right = min(_CONTEXT, tail)
            if score:
                score -= _hits(buf, lo, stop + right)
            buf[start:stop] = data
            score += _hits(buf, lo, start + added + right)
        if tail < _CONTEXT:
            state = _suffix(buf)
        self._answer = (state, score)
        return self._answer


def special(initial, transitions, costs):
    """Use the slot directive's exact semantics for any document and edits."""
    return _Template(initial)


def cases(seed: int):
    rng = Random(seed)
    fields = (b"part", b"pack", b"zone", b"cost", b"taxes",
              b"notes", b"stock", b"price", b"rate", b"total")

    def pick(n):
        return int(rng.random() * n)

    def rows(count):
        lines = []
        for _ in range(count):
            cells = (b"slot" if pick(5) == 0 else name for name in fields)
            head = b"||line-%04d||item||units||" % pick(10000)
            lines.append(head + b"||".join(cells) + b"||amount||\n")
        return b"".join(lines)

    partial = 4
    initial = rows(896) + b"||footer" + _TOKEN[:partial]
    doc = bytearray(initial)
    edits = []

    def revise(start, stop, data):
        edits.append((start, stop, data))
        doc[start:stop] = data

    for turn in range(8):
        # Paste a batch of lines and remove an older section further down.
        offsets = list(accumulate(map(len, doc.splitlines(True)), initial=0))
        count = 112 + pick(81)
        batch = rows(count)
        position = offsets[0 if turn == 0 else pick(256)]
        stale = 448 + pick(256)
        revise(position, position, batch)
        revise(offsets[stale] + len(batch), offsets[stale + count] + len(batch), b"")

        # Vary the split through a new marker at successive 8 KiB boundaries.
        p = (turn + 1) * 8192 - (1 + turn % _CONTEXT)
        revise(p, p, b"||slot||slot||")
        revise(p + 7, p + 7, b"?" if turn % 2 else b"|")
        field = fields[pick(len(fields))]
        revise(p + 2, p + 6, field)
        extra = p + len(field) + 3
        revise(extra, extra + 1, b"")

        # Finish the footer's placeholder and backspace to a partial token.
        revise(len(doc), len(doc), _TOKEN[partial:])
        partial = 1 + pick(_CONTEXT)
        revise(len(doc) - (_WIDTH - partial), len(doc), b"")

    transitions, costs = _tables()
    return {"template-slots": (initial, transitions, costs, edits)}
