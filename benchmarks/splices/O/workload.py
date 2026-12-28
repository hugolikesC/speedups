"""Count all starts of a literal LF, three hyphens, LF in an editable log."""

import random
import re
from collections.abc import Callable


_Summary = tuple[int, bytes, bytes]
_Sample = tuple[bytes, Callable[[bytes], _Summary], Callable[[_Summary, _Summary], _Summary],
                list[tuple[int, int, bytes]]]
_MARKER = b"\n---\n"
_EDGE = len(_MARKER) - 1
_BLOCK = 65_536
_START = re.compile(rb"\n(?=---\n)")


def _count(data, lo, hi):
    """Count matches completely contained in [lo, hi), including overlaps."""
    if hi - lo < 9:  # Two starts need at least nine bytes.
        return data.count(_MARKER, lo, hi)
    total = 0
    while hi - lo > _BLOCK + _EDGE:
        # Own _BLOCK starts. The extra bytes only satisfy the lookahead.
        total += len(_START.findall(data, lo, lo + _BLOCK + _EDGE))
        lo += _BLOCK
    return total + len(_START.findall(data, lo, hi))


def scan(data: bytes) -> _Summary:
    return _count(data, 0, len(data)), data[:_EDGE], data[-_EDGE:]


def merge(left: _Summary, right: _Summary) -> _Summary:
    a, head_a, tail_a = left
    b, head_b, tail_b = right
    crossing = (tail_a + head_b).count(_MARKER)
    return a + b + crossing, (head_a + head_b)[:_EDGE], (tail_a + tail_b)[-_EDGE:]


class _Counter:
    __slots__ = ("_data", "_answer")

    def __init__(self, initial, answer):
        self._data = bytearray(initial)
        self._answer = answer

    def value(self):
        return self._answer

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self._answer
        buf = self._data
        n = len(buf)
        total, head, tail = self._answer
        lo = max(0, start - _EDGE)
        hi = min(n, stop + _EDGE)
        if 2 * (hi - lo) >= n:
            # The two windows together would cover at least the new size.
            buf[start:stop] = data
            total = _count(buf, 0, len(buf))
        else:
            total -= _count(buf, lo, hi)
            buf[start:stop] = data
            total += _count(buf, lo, hi + len(buf) - n)
        if start < _EDGE:
            head = bytes(buf[:_EDGE])
        if n - stop < _EDGE:
            tail = bytes(buf[-_EDGE:])
        self._answer = total, head, tail
        return self._answer


def special(initial, scan, merge):
    """Use the known delimiter semantics for incremental counting."""
    return _Counter(initial, scan(initial))


# Each repair is (imported line, start, stop, replacement) relative to the line.
_REPAIRS = (
    (b"--\n", 2, 2, b"-"),
    (b"---\r\n", 3, 4, b""),
    (b"--=\n", 2, 3, b"-"),
    (b"------\n", 3, 3, b"\n"),
)


def _key(number):
    return b"work order %04d\n" % number


def cases(seed: int) -> dict[str, _Sample]:
    """Make a workshop notebook and a sequence of edits in current offsets."""
    rng = random.Random(seed)

    def pick(items):
        return items[int(rng.random() * len(items))]

    def card(number):
        bay = pick((b"north", b"west", b"assembly", b"finishing", b"tool room"))
        job = pick((b"align rollers", b"clean air filter", b"check belt tension",
                    b"replace drive pin", b"calibrate gauge", b"inspect guard"))
        state = pick((b"queued", b"open", b"on hold"))
        note = pick((b"before next shift", b"see inspection log", b"parts on shelf",
                     b"check at 20\xc2\xb0C", b"confirm with operator"))
        return (b"---\n" + _key(number) + b"bay: " + bay + b"\njob: " + job
                + b"\nstate: " + state + b"\nnote: " + note + b"\n")

    cards = [card(i) for i in range(960)]
    visits = []
    for zone in range(12):
        # Each zone has room for local cuts and a separate receiving area.
        i = zone * 80 + int(rng.random() * 22)
        j = ((zone + 6) % 12) * 80 + 60 + int(rng.random() * 18)
        repair = _REPAIRS[zone % len(_REPAIRS)]
        cards[i + 1] = repair[0] + cards[i + 1][4:]
        visits.append((i, j, repair))

    initial = b"# Service desk\n" + b"".join(cards)
    doc = bytearray(initial)
    edits = []

    def change(start, stop, payload):
        edits.append((start, stop, payload))
        doc[start:stop] = payload

    def field(number, name, value):
        start = doc.index(name, doc.index(_key(number))) + len(name)
        change(start, doc.index(b"\n", start), value)

    change(0, len(b"# Service desk"), b"# Workshop dispatch log")
    for zone, (i, j, repair) in enumerate(visits):
        # Repair an import error, update a status and add a shift note.
        broken, a, b, payload = repair
        pos = doc.index(_key(i + 1)) - len(broken)
        change(pos + a, pos + b, payload)
        field(i, b"state: ", pick((b"finished", b"needs parts", b"under review")))
        pos = doc.index(_key(i + 1)) - 4
        change(pos, pos, b"verified on shift %02d\n" % (zone + 1))

        # Clearing a card leaves two separators sharing the same LF.
        pos = doc.index(_key(i + 2))
        change(pos, doc.index(_key(i + 3)) - 4, b"")
        if zone % 2:
            change(pos - 4, pos, b"")
        else:
            change(pos, pos, card(960 + zone)[4:])

        # Cut a batch of related jobs and paste before a distant order.
        size = pick((1, 2, 4, 9, 18, 32))
        first = doc.index(_key(i + 4)) - 4
        last = doc.index(_key(i + 4 + size)) - 4
        bundle = bytes(doc[first:last])
        change(first, last, b"")
        dest = doc.index(_key(j)) - 4
        change(dest, dest, bundle)
        field(j, b"note: ", pick((b"moved to next shift", b"ready for test",
                                   b"awaiting a replacement spindle")))

    change(len(doc), len(doc), card(1000))
    return {"workshop-separators": (initial, scan, merge, edits)}
