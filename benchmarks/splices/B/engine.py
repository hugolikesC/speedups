"""An editable byte sequence with cached ordered block summaries."""

from itertools import accumulate


_MIN = 512


def _parts(text, grain):
    """Split an oversized region into regular parts without a tiny tail."""
    step = 2 * grain
    cut = (len(text) - grain) // step * step
    return [text[i:i + step] for i in range(0, cut, step)] + [text[cut:]]


def _measure(pieces, scan):
    """Adjacent equal bytes can share a result without hashing the document."""
    previous = pieces[0]
    raw = [scan(previous)]
    for part in pieces[1:]:
        raw.append(raw[-1] if part == previous else scan(part))
        previous = part
    return raw


class _Editor:
    # Each row is (bytes, local summary, ordered fold). The fold is a prefix
    # through the focus and a suffix beyond it. Only typing suspends one row.
    __slots__ = ("_scan", "_merge", "_grain", "_rows", "_focus", "_base",
                 "_size", "_caret", "_typing", "_total")

    def __init__(self, initial, scan, merge):
        self._scan = scan
        self._merge = merge
        self._reset(initial)

    def _reset(self, text):
        self._size = self._caret = n = len(text)
        self._grain = max(_MIN, (n + 31) // 32)
        self._typing = None
        if n <= 4 * self._grain:
            self._total = raw = self._scan(text)
            self._rows = [(text, raw, raw)]
            self._focus = self._base = 0
            return raw
        pieces = _parts(text, self._grain)
        raw = _measure(pieces, self._scan)
        self._rows = list(zip(pieces, raw, accumulate(raw, self._merge)))
        self._focus = len(pieces) - 1
        self._base = n - len(pieces[-1])
        self._total = self._rows[-1][2]
        return self._total

    def value(self):
        return self._total

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self._total
        rows, k, base = self._rows, self._focus, self._base
        part = rows[k][0]
        size, g = self._size, self._grain
        typing = self._typing
        # Consecutive insertions need neither a block copy nor a fresh
        # scan of any previous keystrokes. The caret is always in this row.
        if start == stop == self._caret and size:
            pending = len(typing[2]) if typing is not None else 0
            if len(part) + pending + len(data) <= 4 * g:
                return self._type(part, start - base, data)

        if typing is not None and typing[2]:
            buf = typing[2]
            cut = self._caret - base - len(buf)
            part = b"".join((part[:cut], buf, part[cut:]))
            rows[k] = (part, None, None)
            buf.clear()

        delta = len(data) - (stop - start)
        new_size = size + delta
        length = len(part) + delta

        # The common case keeps the partition and every outside fold intact.
        if (base <= start and stop <= base + len(part) and
                (length >= g or len(rows) == 1) and length <= 4 * g):
            a, b = start - base, stop - base
            if not delta and part.startswith(data, a):
                return self._total
            self._typing = None
            self._caret = start + len(data)
            self._size = new_size
            return self._update(part[:a] + data + part[b:])

        if start == 0 and stop == size:
            # A caller may resend the document after a small edit. Peel
            # complete, exactly equal end blocks without joining old bytes.
            end = len(data)
            for block, _, _ in rows:
                if not data.startswith(block, start):
                    break
                start += len(block)
            if start == end == size:
                return self._total
            for block, _, _ in reversed(rows):
                if start == stop or not data.endswith(block, start, end):
                    break
                stop -= len(block)
                end -= len(block)
            if start or stop < size:
                return self._splice(start, stop, data[start:end], new_size)
            return self._reset(data)
        return self._splice(start, stop, data, new_size)

    def _update(self, text):
        rows, k = self._rows, self._focus
        raw = self._scan(text)
        head = self._merge(rows[k - 1][2], raw) if k else raw
        rows[k] = (text, raw, head)
        self._total = self._merge(head, rows[k + 1][2]) if k + 1 < len(rows) else head
        return self._total

    def _type(self, part, offset, data):
        """Cache both sides of the caret. Later inserts scan only new bytes."""
        rows, k, merge = self._rows, self._focus, self._merge
        if self._typing is not None:
            head, tail, pending = self._typing
            pending.extend(data)
            head = merge(head, self._scan(data))
        else:
            pending = bytearray(data)
            if offset == len(part):
                head = merge(rows[k][2], self._scan(data))
                tail = rows[k + 1][2] if k + 1 < len(rows) else None
            elif not self._caret:
                head, tail = self._scan(data), self._total
            else:
                head = self._scan(part[:offset] + data)
                if k:
                    head = merge(rows[k - 1][2], head)
                tail = self._scan(part[offset:]) if offset else rows[k][1]
                if k + 1 < len(rows):
                    tail = merge(tail, rows[k + 1][2])
            # This one row needs its local summary only if we move past it.
            rows[k] = (part, None, None)
        self._typing = (head, tail, pending)
        self._caret += len(data)
        self._size += len(data)
        self._total = merge(head, tail) if self._caret < self._size else head
        return self._total

    def _orient(self, first, last):
        """Leave prefixes before first and suffixes after last, inclusive cut."""
        rows, k, merge = self._rows, self._focus, self._merge
        if self._typing is not None:
            if not first <= k <= last:
                part = rows[k][0]
                raw = self._scan(part)
                head = merge(rows[k - 1][2], raw) if k and k < first else raw
                rows[k] = (part, raw, head)
            self._typing = None
        for p in range(k + 1, first):
            part, raw, _ = rows[p]
            rows[p] = (part, raw, merge(rows[p - 1][2], raw))
        for p in range(k, last, -1):
            part, raw, _ = rows[p]
            fold = merge(raw, rows[p + 1][2]) if p + 1 < len(rows) else raw
            rows[p] = (part, raw, fold)

    def _splice(self, start, stop, data, new_size):
        rows, g = self._rows, self._grain
        i = j = self._focus
        lo = self._base
        hi = lo + len(rows[i][0])
        # Walk from the previous edit. Exact deletion boundaries leave
        # adjacent blocks intact. Insertions can belong to either neighbor.
        while stop <= lo and start < lo:
            i -= 1
            hi = lo
            lo -= len(rows[i][0])
            j = i
        while start >= hi and stop > hi:
            j += 1
            lo = hi
            hi += len(rows[j][0])
            i = j
        while start < lo:
            i -= 1
            lo -= len(rows[i][0])
        while stop > hi:
            j += 1
            hi += len(rows[j][0])

        end = rows[j][0]
        text = rows[i][0][:start - lo] + data + end[len(end) - (hi - stop):]
        if new_size == self._size:
            if text == (rows[i][0] if i == j else b"".join(r[0] for r in rows[i:j + 1])):
                return self._total

        # Resize with hysteresis. Only a substantial size change can trigger
        # this rebuild. The edited range has already been removed from text.
        if new_size > 64 * g or (g > _MIN and new_size < 8 * g):
            return self._reset(b"".join([r[0] for r in rows[:i]] + [text] +
                                        [r[0] for r in rows[j + 1:]]))

        if 0 < len(text) < g:
            if i:
                i -= 1
                lo -= len(rows[i][0])
                text = rows[i][0] + text
            elif j + 1 < len(rows):
                j += 1
                text += rows[j][0]

        self._orient(i, j)
        self._size, self._caret = new_size, start + len(data)
        if not text:
            # A whole-block deletion needs no scan.
            del rows[i:j + 1]
            if not i:
                part, raw, self._total = rows[0]
                rows[0] = (part, raw, raw)
                self._focus = self._base = 0
                return self._total
            k = i - 1
            self._base = lo - len(rows[k][0])
        elif len(text) <= 4 * g:
            if i != j:
                del rows[i + 1:j + 1]
            self._focus, self._base = i, lo
            return self._update(text)
        else:
            parts = _parts(text, g)
            step = 2 * g
            p = min(len(parts) - 1, max(self._caret - lo - 1, 0) // step)
            k = i + p
            self._base = lo + p * step
            rows[i:j + 1] = [(b, s, None) for b, s in zip(parts, _measure(parts, self._scan))]
            for q in range(i, k + 1):
                part, raw, _ = rows[q]
                head = self._merge(rows[q - 1][2], raw) if q else raw
                rows[q] = (part, raw, head)
            for q in range(i + len(parts) - 1, k, -1):
                part, raw, _ = rows[q]
                tail = self._merge(raw, rows[q + 1][2]) if q + 1 < len(rows) else raw
                rows[q] = (part, raw, tail)

        self._focus = k
        total = rows[k][2]
        if k + 1 < len(rows):
            total = self._merge(total, rows[k + 1][2])
        self._total = total
        return total


def make(initial, scan, merge):
    """Return an independent editor for an associative ordered summary."""
    return _Editor(initial, scan, merge)
