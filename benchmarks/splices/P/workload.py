"""Byte-width checks while editing a food hall's plain-text menu."""
from bisect import bisect_right
from itertools import accumulate
from random import Random


def scan(data):
    """LF count, first and last line widths, and maximum line width in bytes."""
    lines = data.split(b"\n")
    return len(lines) - 1, len(lines[0]), len(lines[-1]), max(map(len, lines))


def merge(left, right):
    a, first, tail, x = left
    b, head, last, y = right
    joined = tail + head
    return a + b, first if a else joined, last if b else joined, max(x, y, joined)


# Each span includes the terminating LF. A virtual LF follows the last line.
_MIN = 64


def _spans(data):
    return [len(line) + 1 for line in data.split(b"\n")]


class _Block:
    __slots__ = ("spans", "ends", "peak")

    def __init__(self, spans):
        self.spans = spans
        self.ends = list(accumulate(spans))
        self.peak = max(spans)


class _Layout:
    def __init__(self, initial):
        self.blocks = []
        self._repack(0, 0, _spans(initial))

    def _repack(self, lo, hi, spans):
        # One neighbor suffices to avoid a small block unless this is the only one.
        blocks = self.blocks
        if len(spans) < _MIN:
            if lo:
                lo -= 1
                spans = blocks[lo].spans + spans
            elif hi < len(blocks):
                spans.extend(blocks[hi].spans)
                hi += 1
        new = []
        i = 0
        while len(spans) - i >= 2 * _MIN:
            new.append(_Block(spans[i:i + _MIN]))
            i += _MIN
        new.append(_Block(spans[i:]))
        blocks[lo:hi] = new
        return self._index()

    def _index(self):
        end = rows = peak = 0
        limits = []
        for block in self.blocks:
            end += block.ends[-1]
            limits.append(end)
            rows += len(block.spans)
            if block.peak > peak:
                peak = block.peak
        self.limits = limits
        self.answer = (rows - 1, self.blocks[0].spans[0] - 1,
                       self.blocks[-1].spans[-1] - 1, peak - 1)
        return self.answer

    def _locate(self, offset):
        group = bisect_right(self.limits, offset)
        if group:
            offset -= self.limits[group - 1]
        ends = self.blocks[group].ends
        row = bisect_right(ends, offset)
        return group, row, ends[row] - offset - 1  # Bytes before the next LF.

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        lo, i, available = self._locate(start)
        source = self.blocks[lo].spans
        removed = stop - start
        if removed <= available:
            if b"\n" not in data:
                delta = len(data) - removed
                if not delta:
                    return self.answer
                source[i] += delta
                self.blocks[lo] = _Block(source)
                return self._index()
            hi, j, suffix = lo, i, available - removed
        else:
            hi, j, suffix = self._locate(stop)

        inserted = _spans(data)
        inserted[0] += source[i] - 1 - available
        inserted[-1] += suffix  # May update the same line a second time.
        inserted[:0] = source[:i]
        inserted.extend(self.blocks[hi].spans[j + 1:])
        return self._repack(lo, hi + 1, inserted)


def special(initial, scan, merge):
    return _Layout(initial)


_MAINS = ("Roasted pumpkin", "Sautéed mushrooms", "Sesame-crusted tofu",
          "Spiced cauliflower", "Charred aubergine", "Crispy bean fritters")
_BASES = ("pearl barley", "brown rice", "warm lentils", "soba noodles", "couscous")
_SIDES = ("cucumber ribbons", "pickled radishes", "minted cabbage", "shaved fennel")
_SAUCES = ("lemon tahini", "chilli-lime relish", "coriander chutney", "jalapeño crema")


def _code(stall, number):
    return f"{stall:02d}-{number:02d}  ".encode()


def cases(seed: int):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def pick(options):
        return options[draw(len(options))]

    def dish(stall, number):
        title = f"{pick(_MAINS)} on {pick(_BASES)}  $1{draw(9)}.50"
        detail = f"served with fresh {pick(_SIDES)} and {pick(_SAUCES)}"
        return _code(stall, number) + title.encode(), detail.encode()

    lines = [b"Market hall lunch menu"]
    for stall in range(1, 17):
        lines.append(f"\nCounter {stall:02d}".encode())
        for number in range(1, 10):
            title, detail = dish(stall, number)
            lines.extend((title, b"    " + detail))
    lines.append(b"\nOrders close at 17:00")
    initial = doc = b"\n".join(lines)
    edits = []

    def edit(start, stop, data):
        nonlocal doc
        edits.append((start, stop, data))
        doc = doc[:start] + data + doc[stop:]

    draft = b"Draft | "
    edit(0, 0, draft)
    edit(len(doc), len(doc), b"\n")
    edit(len(doc), len(doc), b"Pickup at the main desk")
    for stall in range(1, 17):
        # Retire a two-line dish, paste the incoming special, then proof and wrap it.
        pos = doc.index(_code(stall, 1 + draw(9)))
        end = doc.index(b"\n", doc.index(b"\n", pos) + 1) + 1
        edit(pos, end, b"")
        title, detail = dish(stall, 10)
        edit(pos, pos, title + b" " + detail + b"\n")
        if stall % 3:
            price = pos + len(title) - 2
            edit(price, price + 2, b"00")
        else:
            label = pos + len(_code(stall, 10))
            edit(label, label, b"New ")
        word = doc.index(b"fresh ", pos)
        edit(word, word + 6, b"")
        wrap = doc.index(b" served with ", pos)
        edit(wrap, wrap + 1, b"\n    ")

        if stall == 4:
            edit(len(doc) - 4, len(doc), b"counter")
        if stall == 8:
            edit(len(doc), len(doc), b"\n\nWeekend orders close at 16:30\n")
        if stall == 12:
            edit(doc.index(b"\n\nWeekend"), len(doc), b"")
    edit(0, len(draft), b"")
    edit(len(doc), len(doc), b".")
    return {"menu-layout": (initial, scan, merge, edits)}
