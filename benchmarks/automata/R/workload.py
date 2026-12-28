"""Check a staging file containing one signed decimal reading per line."""

import re
from random import Random


START, SIGN, INTEGER, POINT, FRACTION, DAMAGED = range(6)


def _step(state, byte):
    if byte == 10:
        # An empty or unfinished field becomes an error at its terminator.
        return START, int(state in (START, SIGN, POINT))
    if state == DAMAGED:
        return DAMAGED, 0
    if 48 <= byte <= 57:
        return (FRACTION if state in (POINT, FRACTION) else INTEGER), 0
    if state == START and byte in (43, 45):
        return SIGN, 0
    if state == INTEGER and byte == 46:
        return POINT, 0
    return DAMAGED, 1


def _tables():
    transitions, costs = [], []
    for state in range(6):
        targets, charges = zip(*(_step(state, byte) for byte in range(256)))
        transitions.append(targets)
        costs.append(charges)
    return tuple(transitions), tuple(costs)


# These substitutions preserve both transition and cost in every source state.
_SHAPE = bytes.maketrans(b"-123456789", b"+000000000")
# At each line start consume one byte, even LF, only for a bad closed field.
_BAD_LINE = re.compile(rb"^(?!\+?0+(?:\.0+)?\n).", re.MULTILINE | re.DOTALL)
_OPEN = re.compile(rb"\+?0+(?:\.(0*))?")


def _inspect(buf, left, right):
    """Start just after an LF or at offset zero. Include any closing LF."""
    # The LF preceding left, when present, bounds this reverse search.
    tail = buf.rfind(b"\n", 0, right) + 1
    errors = sum(1 for _ in _BAD_LINE.finditer(buf, left, tail))
    if tail == right:
        return START, errors
    if right == tail + 1 and buf[tail] == 43:
        return SIGN, errors
    match = _OPEN.fullmatch(buf, tail, right)
    if match is None:
        return DAMAGED, errors + 1
    digits = match.start(1)
    if digits < 0:
        return INTEGER, errors
    return (POINT if digits == right else FRACTION), errors


class _Readings:
    __slots__ = ("_buf", "_answer")

    def __init__(self, initial):
        self._buf = bytearray(initial.translate(_SHAPE))
        self._answer = _inspect(self._buf, 0, len(self._buf))

    def value(self):
        return self._answer

    def replace(self, start, stop, data):
        buf = self._buf
        patch = data.translate(_SHAPE)
        shift = len(patch) - (stop - start)
        if shift == 0 and buf.startswith(patch, start):
            return self._answer

        left = buf.rfind(b"\n", 0, start) + 1
        separator = buf.find(b"\n", stop)
        right = len(buf) if separator < 0 else separator + 1
        state, errors = self._answer
        if left == 0 and right == len(buf):
            errors = 0
        elif errors:
            # Nonnegative costs let a clean document skip the old scan.
            errors -= _inspect(buf, left, right)[1]

        buf[start:stop] = patch
        new_state, new_errors = _inspect(buf, left, right + shift)
        if separator < 0:
            state = new_state
        self._answer = state, errors + new_errors
        return self._answer


def special(initial, transitions, costs):
    """The six-state decimal grammar is fixed for this application."""
    return _Readings(initial)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def whole():
        return b"%05d" % (10000 + pick(90000))

    def hundredths():
        return b"%02d" % pick(100)

    def reading():
        sign = (b"", b"+", b"-")[pick(3)]
        return sign + whole() + (b"." + hundredths() if pick(3) else b"")

    initial = b"".join(reading() + b"\n" for _ in range(8192))
    initial += b"-" + whole() + b"." + hundredths()
    doc, edits = initial, []

    def splice(a, b, data):
        nonlocal doc
        edits.append((a, b, data))
        doc = doc[:a] + data + doc[b:]

    faults = (b"\xff", b",", b"\t", b"e", b" ", b"/", b"\r", b"\0")
    for turn, fault in enumerate(faults):
        # Offsets stay valid through the repairs, which restore every width.
        starts = [0]
        for line in doc.split(b"\n")[:-1]:
            starts.append(starts[-1] + len(line) + 1)
        count = len(starts) - 1
        pos = starts[1 + pick(count)] - 2
        digit = 48 + (doc[pos] - 48 + 1 + pick(9)) % 10
        splice(pos, pos + 1, bytes([digit]))

        pos = 0 if turn == 0 else starts[pick(count // 2)] + 2
        gap = starts[count // 2 + pick(count // 2)]
        original = doc[pos:pos + 1]
        splice(pos, pos + 1, fault)
        splice(gap, gap, b"\n")
        splice(pos, pos + 1, original)
        splice(gap, gap + 1, b"")

        # Alternate moving a batch of complete rows forward and backward.
        width = 24 + pick(105)
        third = count // 3
        low = 0 if turn < 2 else pick(third)
        high = 2 * third + pick(third - width)
        src, dst = (high, low) if turn % 2 else (low, high)
        a, b, target = starts[src], starts[src + width], starts[dst]
        block = doc[a:b]
        splice(a, b, b"")
        if target > b:
            target -= b - a
        splice(target, target, block)

        if turn % 2 == 0:
            # A new reading arrives in packets with an unresolved fraction.
            for part in (b"\n", (b"+", b"-")[pick(2)], whole(), b".", b"?"):
                splice(len(doc), len(doc), part)
            splice(len(doc) - 1, len(doc), hundredths())
        else:
            # A retransmission uses a decimal comma. Repair it in place.
            splice(len(doc) - 2, len(doc), b"")
            splice(len(doc) - 1, len(doc), b"," + hundredths())
            splice(len(doc) - 3, len(doc) - 2, b".")

    transitions, costs = _tables()
    return {"decimal-readings": (initial, transitions, costs, edits)}
