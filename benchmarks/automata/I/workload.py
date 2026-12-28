"""Line-break counts for a source editor importing RGB regression cases."""

from random import Random


def _tables():
    # A CR already earns one break. Its only unfinished business is whether
    # a following LF should be absorbed into that same break.
    cr = tuple(int(c == 13) for c in range(256))
    either = tuple(int(c == 13 or c == 10) for c in range(256))
    return (cr, cr), (either, cr)


def _weight(buf, first, last, left_cr, right_lf):
    """Breaks inside a span minus CRLF joins to its fixed surroundings."""
    if first == last:
        return -(left_cr and right_lf)
    if first + 1 == last:
        c = buf[first]
        return int((c == 13 and not right_lf) or (c == 10 and not left_cr))
    total = buf.count(b"\r", first, last) + buf.count(b"\n", first, last)
    total -= buf.count(b"\r\n", first, last)
    total -= left_cr and buf[first] == 10
    total -= right_lf and buf[last - 1] == 13
    return total


class _Source:
    """Keep a burst of typing in a separate insertion until the cursor leaves."""

    def __init__(self, initial):
        self.base = bytearray(initial)
        self.insert = bytearray()
        self.at = 0
        self.answer = (int(initial.endswith(b"\r")),
                       _weight(initial, 0, len(initial), False, False))

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self.answer
        base, insert, at = self.base, self.insert, self.at
        if start == 0 and stop == len(base) + len(insert):
            self.__init__(data)
            return self.answer

        # The document is base[:at] + insert + base[at:]. Materialize the
        # insertion only if the next edit touches a different part of the file.
        if insert and not (at <= start and stop <= at + len(insert)):
            base[at:at] = insert
            insert.clear()
        if insert or (start == stop and start < len(base)):
            if not insert:
                at = self.at = start
            buf, lo, hi = insert, start - at, stop - at
            left = buf[lo - 1] == 13 if lo else at > 0 and base[at - 1] == 13
            right = buf[hi] == 10 if hi < len(buf) else base[at] == 10
        else:
            buf, lo, hi = base, start, stop
            left = lo > 0 and buf[lo - 1] == 13
            right = hi < len(buf) and buf[hi] == 10

        pending, score = self.answer
        if lo == hi and len(data) == 1:
            # A single byte adds at most one break, even inside a CRLF.
            c = data[0]
            score += (left and right) or (c == 13 and not right) or (c == 10 and not left)
            buf.insert(lo, c)
        else:
            score -= _weight(buf, lo, hi, left, right)
            score += _weight(data, 0, len(data), left, right)
            buf[lo:hi] = data
        # An outstanding insertion always has a nonempty suffix in base.
        if buf is base:
            pending = int(base.endswith(b"\r"))
        self.answer = pending, score
        return self.answer


def special(initial, transitions, costs):
    """The tables must describe this two-state CR/LF scanner."""
    return _Source(initial)


_ENDINGS = (b"\n", b"\r\n", b"\r", b"\n", b"\r\n", b"\n", b"\r", b"\r\n")
_TAGS = (b"icon", b"plot", b"logo", b"tile")
_ROWS = 144


def cases(seed: int):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def vector(group, index):
        r, g, b = pick(256), pick(256), pick(256)
        return (b'    ("%02d-%03d", (%3d, %3d, %3d), "#%02x%02x%02x"),'
                % (group, index, r, g, b, r, g, b))

    # Different tools supplied the eight batches. Keep their native breaks.
    doc = bytearray(b'"""RGB formatting examples."""\n\nSWATCHES = [\n')
    for group, sep in enumerate(_ENDINGS):
        doc.extend(b"    # Palette %d: " % group + sep)
        for index in range(_ROWS):
            doc.extend(vector(group, index) + sep)
    doc.extend(b"]\r")
    initial = bytes(doc)
    edits = []

    def change(start, stop, data):
        edits.append((start, stop, data))
        doc[start:stop] = data

    change(len(doc), len(doc), b"\n")
    for stage, group in enumerate(sorted(range(len(_ENDINGS)), key=lambda _: draw())):
        sep = _ENDINGS[group]
        marker = b"    # Palette %d: " % group
        p = doc.index(marker) + len(marker)
        tag = _TAGS[pick(len(_TAGS))]
        for byte in tag[:-1] + b"x":
            change(p, p, bytes((byte,)))
            p += 1
        change(p - 1, p, b"")
        change(p - 1, p - 1, tag[-1:])

        # Update one test vector and drop an obsolete one elsewhere in the set.
        index = pick(_ROWS // 2)
        a = doc.index(b'    ("%02d-%03d"' % (group, index))
        change(a, doc.index(sep, a), vector(group, index))
        index = _ROWS // 2 + pick(_ROWS // 2)
        a = doc.index(b'    ("%02d-%03d"' % (group, index))
        change(a, doc.index(sep, a) + len(sep), b"")

        # Normalize the heading's break. A byte diff preserves its outer CR
        # and LF when applying a clipboard import in two successive chunks.
        if sep == b"\n":
            change(p, p, b"\r")
        elif sep == b"\r":
            change(p + 1, p + 1, b"\n")
        p += 1
        width = 16 + pick(40)
        for part in range(2):
            first = _ROWS + part * width
            rows = (vector(group, first + i) for i in range(width))
            chunk = b"\n" + b"\r\n".join(rows) + b"\r"
            change(p, p, chunk)
            p += len(chunk)

        if stage == 3:
            # Leave the last CR pending while the remaining sections change.
            footer = (b"\r\ndef test_literals():\r\n"
                      b"    for label, rgb, expected in SWATCHES:\r\n"
                      b'        assert "#%02x%02x%02x" % rgb == expected, label\r')
            change(len(doc), len(doc), footer)
    change(len(doc), len(doc), b"\n")
    transitions, costs = _tables()
    return {"source-lines": (initial, transitions, costs, edits)}
