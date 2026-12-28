"""Mixed line endings in a Markdown notebook assembled from render logs."""

from random import Random


def scan(data):
    """Byte length, lone CR, lone LF, CRLF, starts LF, ends CR, ends LF."""
    pairs = data.count(b"\r\n")
    return (len(data), data.count(b"\r") - pairs, data.count(b"\n") - pairs,
            pairs, data.startswith(b"\n"), data.endswith(b"\r"), data.endswith(b"\n"))


def merge(left, right):
    if not left[0]:
        return right
    if not right[0]:
        return left
    join = left[5] and right[4]
    return (left[0] + right[0], left[1] + right[1] - join,
            left[2] + right[2] - join, left[3] + right[3] + join,
            left[4], right[5], right[6])


def _contribution(buf, lo, hi, before_cr, after_lf):
    """Raw CR and LF inside a span, plus pairs inside or across its edges."""
    if lo == hi:
        return 0, 0, before_cr and after_lf
    if hi == lo + 1:
        c = buf[lo]
        return c == 13, c == 10, (before_cr and c == 10) or (c == 13 and after_lf)
    pairs = buf.count(b"\r\n", lo, hi)
    pairs += before_cr and buf[lo] == 10
    pairs += after_lf and buf[hi - 1] == 13
    return buf.count(b"\r", lo, hi), buf.count(b"\n", lo, hi), pairs


_SLACK = 1024


class _Editor:
    """A bytearray with a small gap at the previous edit position."""

    def __init__(self, initial):
        self.buf = bytearray(initial)
        self.pos = self.gap = 0
        self.answer = scan(initial)

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self.answer
        n, cr, lf, pairs, first_lf, last_cr, last_lf = self.answer
        if start == 0 and stop == n:
            self.__init__(data)
            return self.answer

        # Move the gap to the nearer edge of the deletion so the old span is
        # contiguous. Forward typing and backspacing need no gap movement.
        buf, gap, pos = self.buf, self.gap, self.pos
        edge = stop if 2 * pos >= start + stop else start
        if gap and edge < pos:
            buf[edge + gap:pos + gap] = buf[edge:pos]
        elif gap and edge > pos:
            buf[pos:edge] = buf[pos + gap:edge + gap]
        shift = gap if edge == start else 0
        before_cr = start > 0 and buf[start - 1] == 13
        after_lf = stop < n and buf[stop + gap] == 10
        old = _contribution(buf, start + shift, stop + shift, before_cr, after_lf)
        new = _contribution(data, 0, len(data), before_cr, after_lf)
        delta = new[2] - old[2]
        cr += new[0] - old[0] - delta
        lf += new[1] - old[1] - delta
        if start == 0:
            first_lf = data[0] == 10 if data else after_lf
        if stop == n:
            last = data[-1] if data else buf[start - 1]
            last_cr, last_lf = last == 13, last == 10

        end = start + len(data)
        room = stop + gap - end
        if pos == start == stop and room >= 0:
            buf[start:end] = data
        else:
            if room < 0:
                room = _SLACK if stop < n else 0
            elif room > 2 * _SLACK:
                room = 0
            buf[start:stop + gap] = data + bytes(room)
        self.pos, self.gap = end, room
        self.answer = (n + end - stop, cr, lf, pairs + delta, first_lf, last_cr, last_lf)
        return self.answer


def special(initial, scan, merge):
    return _Editor(initial)


_ENDINGS = (b"\r\n", b"\n", b"\r", b"\n", b"\r\n", b"\n", b"\r\n", b"\n")
_ASSETS = (b"poster", b"catalog", b"chart", b"map")
_CHECKS = (b"crop", b"edge", b"tone", b"text")
_TODO = b"- TODO: paste tile report"


def cases(seed: int):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Eight imports, each retaining the source tool's newline convention.
    doc = bytearray()
    for group, sep in enumerate(_ENDINGS):
        for row in range(128):
            doc.extend(sep.join((
                b"## Render %04d" % (group * 128 + row),
                b"- Asset: %s-%05d.svg" % (_ASSETS[pick(4)], pick(100000)),
                b"- Canvas: %d x %d px" % (800 + pick(3200), 600 + pick(2400)),
                b"- State: pending", b"- Inspect: ", _TODO, b"", b"",
            )))
    doc.extend(b"End of notebook")
    initial = bytes(doc)
    edits = []

    def change(start, stop, data):
        edits.append((start, stop, data))
        doc[start:stop] = data

    change(0, 0, b"# Render review\n\n")
    for review, group in enumerate(sorted(range(len(_ENDINGS)), key=lambda _: draw())):
        sep = _ENDINGS[group]
        at = doc.index(b"## Render %04d" % (group * 128 + pick(128)))
        state = doc.index(b"pending", at)
        change(state, state + len(b"pending"), b"reviewed")
        todo = doc.index(_TODO, at)
        change(todo, todo + len(_TODO) + len(sep), b"")

        # Type a review focus with a typo, then backspace and correct it.
        cursor = doc.index(b"- Inspect: ", at) + len(b"- Inspect: ")
        word = _CHECKS[pick(4)]
        for c in word[:-1] + b"z":
            change(cursor, cursor, bytes((c,)))
            cursor += 1
        change(cursor - 1, cursor, b"")
        change(cursor - 1, cursor - 1, word[-1:])

        # Normalize the selected break to CRLF. A byte-based paste keeps the
        # original CR and LF as the outer bytes of two new CRLFs.
        if sep == b"\n":
            change(cursor, cursor, b"\r")
        elif sep == b"\r":
            change(cursor + 1, cursor + 1, b"\n")
        rows = [b"| Tile | Red | Green | Blue |", b"| ---: | --: | ----: | ---: |"]
        for i in range((16, 32, 64, 128)[pick(4)]):
            rows.append(b"| %03d | %3d | %3d | %3d |" % (i, pick(256), pick(256), pick(256)))
        clipboard = _ENDINGS[pick(len(_ENDINGS))]
        p = cursor + 1
        if review == 0:  # Undo a partial selection before pasting the full table.
            partial = b"\n" + clipboard.join(rows[:6]) + b"\r"
            change(p, p, partial)
            change(p, p + len(partial), b"")
        table = b"\n" + clipboard.join(rows) + b"\r"
        change(p, p, table)
        if sep != b"\r\n":
            # Restore the original terminator on the final line of the table.
            trim = p + len(table) - 1 + int(sep == b"\r")
            change(trim, trim + 1, b"")

    change(len(doc), len(doc), b"\r")
    change(len(doc), len(doc), b"\n")
    return {"mixed-endings": (initial, scan, merge, edits)}
