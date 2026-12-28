"""Count exposed commas while editing a backslash-escaped shipment manifest."""

from random import Random

_BLOCK = 1024
_IDENTITY = ((0, 0), (1, 0), (2, 0), (3, 0))
_ESCAPE = ((2, 0), (3, 0), (0, 0), (1, 0))


def _tables():
    # Bit 0 records quoting and bit 1 records a pending escape.
    transitions, costs = [], []
    for state in range(4):
        quoted = state & 1
        row, weights = [quoted] * 256, [0] * 256
        if state < 2:  # No escape pending.
            row[34] = quoted ^ 1
            row[92] = quoted + 2
        if state == 0:
            weights[44] = 1
        transitions.append(tuple(row))
        costs.append(tuple(weights))
    return tuple(transitions), tuple(costs)


def _summary(raw):
    """Compute all four incoming states with shared punctuation masking."""
    lead = len(raw) - len(raw.lstrip(b"\\"))
    if lead == len(raw):
        return _ESCAPE if lead & 1 else _IDENTITY
    first = raw[lead]

    # Resolve pairs before escaped punctuation. NUL has ordinary semantics.
    if 92 in raw:
        raw = raw.replace(b"\\\\", b"\0").replace(b'\\"', b"\0").replace(b"\\,", b"\0")
    state = 2 if raw.endswith(b"\\") else 0
    total = raw.count(b",")
    if 34 in raw:
        spans = raw.split(b'"')
        outside = b"".join(spans[::2]).count(b",")
        state |= (len(spans) - 1) & 1
    else:
        outside = total
    a, b = (state, outside), (state ^ 1, total - outside)

    # An incoming escape changes only how the first non-backslash is read.
    if first == 34:
        return a, b, b, a
    if first == 44:
        adjustment = 1 if lead & 1 else -1
        return a, b, (state, outside + adjustment), b
    return a, b, a, b


def _advance(result, table):
    state, score = result
    end, extra = table[state]
    return end, score + extra


def _prepend(table, suffix):
    a, b, c, d = table
    x, y = _advance(a, suffix), _advance(b, suffix)
    if a == c and b == d:
        return x, y, x, y
    return x, y, _advance(c, suffix), _advance(d, suffix)


class _Manifest:
    """A movable block between stacks of prefix answers and suffix tables."""

    def __init__(self, initial):
        # Entries hold bytes, a block map and a cumulative result or map.
        self.before = [(b"", _IDENTITY, (0, 0))]
        self.after = [(b"", _IDENTITY, _IDENTITY)]
        self.base = 0
        self._install(initial)

    def _push_left(self, data, table):
        self.before.append((data, table, _advance(self.before[-1][2], table)))
        self.base += len(data)

    def _install(self, data):
        i = 0
        while len(data) - i > 2 * _BLOCK:
            part = data[i:i + _BLOCK]
            self._push_left(part, _summary(part))
            i += _BLOCK
        self.active = data[i:]
        self.table = _summary(self.active)
        at_end = _advance(self.before[-1][2], self.table)
        self.answer = _advance(at_end, self.after[-1][2])
        return self.answer

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self.answer
        part, table = self.active, self.table
        while start < self.base:
            if stop >= self.base + len(part):
                # Remove a covered block now. Later offsets shift left.
                stop -= len(part)
            else:
                self.after.append((part, table, _prepend(table, self.after[-1][2])))
            part, table, _ = self.before.pop()
            self.base -= len(part)
        while start > self.base + len(part):
            self._push_left(part, table)
            part, table, _ = self.after.pop()

        # Skip complete deleted blocks without copying the removed bytes.
        prefix = part[:start - self.base]
        end = stop - self.base
        while end > len(part):
            end -= len(part)
            part = self.after.pop()[0]
        changed = prefix + data + part[end:]
        if len(changed) < _BLOCK // 2:
            if len(self.after) > 1:
                changed += self.after.pop()[0]
            elif len(self.before) > 1:
                prev = self.before.pop()[0]
                self.base -= len(prev)
                changed = prev + changed
        return self._install(changed)


def special(initial, transitions, costs):
    """Assume the four-state tables supplied by this application."""
    return _Manifest(initial)


def cases(seed: int) -> dict[str, tuple]:
    unit = Random(seed).random

    def pick(n):
        return int(unit() * n)

    rows = []
    for number in range(1152):
        note = ("sealed", "boxed", "fragile")[pick(3)]
        status = ("queued", "ready", "held", "stored")[pick(4)]
        row = (f'{number:04d},WH-{pick(60):02d},"aisle {pick(120):03d}, '
               f'bay {pick(80):02d}",lot-{number:04d},{note}\\,dry,{status}\n')
        rows.append(row.encode("ascii"))
    # The first chunk stops inside a quoted field with an escape pending.
    initial = b"".join(rows) + b'1152,WH-03,"aisle 008, rack ' + b"\\"
    doc, edits = initial, []

    def edit(i, j, data):
        nonlocal doc
        edits.append((i, j, data))
        doc = doc[:i] + data + doc[j:]

    edit(len(doc), len(doc), b'"B\\" section",lot-1152,fragile' + b"\\")
    edit(len(doc), len(doc), b",dry,ready\n")
    edit(0, 0, b"order,depot,storage,description,handling,status\n")

    regions = list(range(16))
    for i in range(15, 0, -1):
        j = pick(i + 1)
        regions[i], regions[j] = regions[j], regions[i]
    descriptions = (b"packing tape", b"washers", b"glass jars", b"caf\xc3\xa9 filters")
    for region in regions:
        key = f"lot-{72 * region + pick(72):04d}".encode()
        start = doc.index(key)
        if region % 2 == 0:
            # Wrap a description containing a comma, one quote at a time.
            field = key + b", " + descriptions[pick(len(descriptions))]
            edit(start, start + len(key), field)
            edit(start, start, b'"')
            end = start + len(field) + 1
            edit(end, end, b'"')
        else:
            # A dimension initially has an unescaped inch mark.
            field = key + f' {2 + pick(20)}" roll'.encode()
            edit(start, start + len(key), field)
            mark = start + field.index(b'"')
            edit(mark, mark, b"\\")
        comma = doc.index(b"\\,dry", start)
        edit(comma, comma + 1, b"")
        edit(comma, comma + 4, b"\\,cool")

    transitions, costs = _tables()
    return {"manifest-commas": (initial, transitions, costs, edits)}
