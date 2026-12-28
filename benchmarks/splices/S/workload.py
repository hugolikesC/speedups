"""Count unquoted separators while a stocktake sheet is being edited."""

from random import Random


def scan(data):
    """Quote parity, then comma and LF counts outside and inside quotes."""
    commas, lines = data.count(b","), data.count(b"\n")
    if b'"' not in data:
        return 0, commas, lines, 0, 0
    parts = data.split(b'"')
    quoted = b"".join(parts[1::2])
    inner_c, inner_l = quoted.count(b","), quoted.count(b"\n")
    return (len(parts) - 1) & 1, commas - inner_c, lines - inner_l, inner_c, inner_l


def merge(a, b):
    p, commas, lines, inner_c, inner_l = a
    q, c0, l0, c1, l1 = b
    if p:
        c0, l0, c1, l1 = c1, l1, c0, l0
    return p ^ q, commas + c0, lines + l0, inner_c + c1, inner_l + l1


# Fixed translation tables for binary digits in byte order.
_MARKS = b'",\n'
_ORDINARY = bytes(range(256)).translate(None, _MARKS)
_PRESENT = bytes(48 + (x in _MARKS) for x in range(256))
_COMMA = bytes.maketrans(_MARKS, b"010")
_LF = bytes.maketrans(_MARKS, b"001")


def _planes(data, mask):
    """Return comma, LF and inclusive quote parity bits in marker order."""
    if not mask:
        return 0, 0, 0
    markers = data.translate(None, _ORDINARY)[::-1]
    comma = int(markers.translate(_COMMA), 2)
    lf = int(markers.translate(_LF), 2)
    parity = mask ^ comma ^ lf  # The remaining markers are quotes.
    width = 1
    while width < len(markers):
        parity ^= (parity << width) & mask
        width *= 2
    return comma, lf, parity


class _Index:
    """One bit per byte locates markers. Three bits per marker describe them."""

    def __init__(self, initial):
        self.positions = self.comma = self.lf = self.odd = 0
        self.answer = (0, 0, 0, 0, 0)
        self.replace(0, 0, initial)

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        # Bit i marks byte offset i. Rank maps a byte offset to a marker index.
        span = stop - start
        if len(data) == 1:
            added = int(data[0] in _MARKS)
        else:
            added = int(data[::-1].translate(_PRESENT), 2) if data else 0
        removed = (self.positions >> start) & ((1 << span) - 1) if span else 0
        if not (added or removed) and len(data) == span:
            return self.answer
        left = self.positions & ((1 << start) - 1)
        right = self.positions >> stop
        self.positions = left | (added << start) | (right << (start + len(data)))
        if not (added or removed):
            return self.answer

        i, k = left.bit_count(), added.bit_count()
        j = i + removed.bit_count()
        mask = (1 << k) - 1
        if k == 1:
            x = data[added.bit_length() - 1]
            comma, lf, odd = int(x == 44), int(x == 10), int(x == 34)
        else:
            comma, lf, odd = _planes(data, mask)
        if (j == i + k and ((self.comma >> i) & mask) == comma
                and ((self.lf >> i) & mask) == lf):
            return self.answer  # Positions can change without changing marker order.

        # State before marker r is bit r of (self.odd << 1), including r == 0.
        # Compare the old and new exit states to decide whether to flip the tail.
        states = self.odd << 1
        entering = (states >> i) & 1
        flip = entering ^ ((states >> j) & 1) ^ ((odd << 1) >> k)
        if entering:
            odd ^= mask
        prefix = (1 << i) - 1

        def splice(old, new):
            return (old & prefix) | (new << i) | ((old >> j) << (i + k))

        self.comma = splice(self.comma, comma)
        self.lf = splice(self.lf, lf)
        self.odd = splice(self.odd, odd)
        if flip:
            self.odd ^= ((1 << right.bit_count()) - 1) << (i + k)
        inner_c = (self.comma & self.odd).bit_count()
        inner_l = (self.lf & self.odd).bit_count()
        self.answer = (self.answer[0] ^ flip, self.comma.bit_count() - inner_c,
                       self.lf.bit_count() - inner_l, inner_c, inner_l)
        return self.answer


def special(initial, scan, merge):
    return _Index(initial)


def cases(seed: int):
    rand = Random(seed).random

    def draw(limit):
        return int(rand() * limit)

    header = b"date,lot,bin,qty,note\n"
    notes = (b"seal, check", b"cold storage", b"hold for review",
             b"tray A\nrecount", b'bin ""north"", dry', b"label intact",
             b"inspect, fragile", b"spare carton", b"pallet 2\nstack 3")
    rows = []
    for lot in range(320):
        note = notes[draw(len(notes))]
        if b"," in note or b"\n" in note:
            note = b'"' + note + b'"'
        prefix = b"2026-12-%02d,LOT-%04d,%c%02d,%03d," % (
            1 + draw(28), lot, 65 + draw(8), 1 + draw(72), 1 + draw(800))
        rows.append(prefix + note + b"\n")
    initial = header + b"".join(rows)
    edits = []

    def offset(row):
        return len(header) + sum(map(len, rows[:row]))

    def edit(row, start, stop, insert):
        origin = offset(row)
        edits.append((origin + start, origin + stop, insert))
        rows[row] = rows[row][:start] + insert + rows[row][stop:]

    # Date, lot and bin occupy 24 bytes including their separators.
    qty_start, note_start = 24, 28
    for turn in range(16):
        # Correct a quantity and append a qualifier, exposing the open-quote state.
        near, far = (0, 240) if turn % 2 == 0 else (240, 0)
        row = near + draw(80)
        qty = int(rows[row][qty_start:qty_start + 3]) + 1 + draw(9)
        edit(row, qty_start, qty_start + 3, b"%03d" % qty)
        if rows[row][note_start] == 34:
            end = len(rows[row]) - 2
            edit(row, end, end + 1, b"")
        else:
            edit(row, note_start, note_start, b'"')
        end = len(rows[row]) - 1
        edit(row, end, end, b", verify" if draw(2) else b"\nrecount")
        end = len(rows[row]) - 1
        edit(row, end, end, b'"')

        # Cut a misplaced run from the opposite end and paste it near the edit.
        first, count = far + draw(78), 1 + draw(3)
        moving = rows[first:first + count]
        text = b"".join(moving)
        start = offset(first)
        edits.append((start, start + len(text), b""))
        del rows[first:first + count]
        target = row - count if first < row else row
        start = offset(target)
        edits.append((start, start, text))
        rows[target:target] = moving
    return {"stocktake-editor": (initial, scan, merge, edits)}
