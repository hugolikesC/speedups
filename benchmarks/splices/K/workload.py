"""Check raw brace nesting while editing a conference programme template."""
from random import Random


_DROP = bytes(c for c in range(256) if c not in b"{}")
_FLAGS = bytes(49 if c in b"{}" else 48 for c in range(256))  # ASCII 1 and 0
_LIMIT = 128


def _walk(braces):
    net = low = high = 0
    for c in braces:
        if c == 123:  # {
            net += 1
            if net > high:
                high = net
        else:
            net -= 1
            if net < low:
                low = net
    return net, low, high


def scan(data):
    return _walk(data.translate(None, _DROP))


def merge(a, b):
    net, low, high = a
    step, bottom, top = b
    return net + step, min(low, net + bottom), max(high, net + top)


def _bits(data):
    # Bit i says whether byte i is a brace. Byte zero is the low bit.
    return int(data.translate(_FLAGS)[::-1] or b"0", 2)


def _groups(braces):
    # Split evenly. A short final slice would fragment under repeated edits.
    n = len(braces)
    count = max(1, (n + _LIMIT - 1) // _LIMIT)
    groups = []
    for i in range(count):
        part = braces[i * n // count:(i + 1) * n // count]
        groups.append((part, _walk(part)))
    return groups


def _fold(groups):
    net = low = high = 0
    for _, (step, bottom, top) in groups:
        if net + bottom < low:
            low = net + bottom
        if net + top > high:
            high = net + top
        net += step
    return net, low, high


class _Template:
    def __init__(self, initial):
        braces = initial.translate(None, _DROP)
        self.mask = _bits(initial)
        self.count = len(braces)
        self.groups = _groups(braces)
        self.result = _fold(self.groups)

    def value(self):
        return self.result

    def replace(self, start, stop, data):
        # Translate the edit from byte offsets into ranks in the brace stream.
        added = data.translate(None, _DROP)
        if not added and start >= self.mask.bit_length():
            return self.result  # Only trailing prose changed.
        head = self.mask & ((1 << start) - 1)
        tail = self.mask >> stop
        lo = head.bit_count()
        hi = self.count - tail.bit_count()
        self.mask = head | (tail << (start + len(data)))
        if added:
            self.mask |= _bits(data) << start
        elif lo == hi:
            return self.result
        self.count += len(added) - (hi - lo)

        groups = self.groups
        i = 0
        while lo >= len(groups[i][0]) and i + 1 < len(groups):
            size = len(groups[i][0])
            lo -= size
            hi -= size
            i += 1
        j = i
        while hi > len(groups[j][0]):
            hi -= len(groups[j][0])
            j += 1

        part = groups[i][0][:lo] + added + groups[j][0][hi:]
        if i == j and part == groups[i][0]:
            return self.result
        if len(part) < _LIMIT // 4:
            if i:
                i -= 1
                part = groups[i][0] + part
            elif j + 1 < len(groups):
                j += 1
                part += groups[j][0]

        if i == j and len(part) <= _LIMIT:
            old = groups[i][1]
            summary = _walk(part)
            groups[i] = part, summary
            if old == summary:
                return self.result
        else:
            groups[i:j + 1] = _groups(part)
        self.result = _fold(groups)
        return self.result


def special(initial, scan, merge):
    return _Template(initial)


def _session(i, rng):
    room = rng.choice((b"Atrium", b"West hall", b"Studio A", b"Forum"))
    kind = rng.choice((b"Workshop", b"Talk", b"Panel", b"Roundtable"))
    return (b"@if(show_%03d){%s | %s | {title_%03d} with {speaker_%03d}. "
            b"@if(live_%03d){Watch online at {link_%03d}.}}\n"
            % (i, room, kind, i, i, i, i))


def cases(seed: int) -> dict[str, tuple]:
    rng = Random(seed)
    initial = b"".join(_session(i, rng) for i in range(144))
    doc = initial
    edits = []

    def change(start, stop, data):
        nonlocal doc
        edits.append((start, stop, data))
        doc = doc[:start] + data + doc[stop:]

    for step, i in enumerate(rng.sample(range(144), 24)):
        row = doc.index(b"@if(show_%03d)" % i)
        room = doc.index(b"{", row) + 1
        change(room, doc.index(b" |", room),
               rng.choice((b"South theatre", b"Studio B", b"Online only")))
        guard = doc.index(b"@if(live_", room)
        text = doc.index(b"{", guard) + 1
        if step % 3 == 0:  # restrict the stream to registered attendees
            change(text, text, b"@if(registered){")
            end = doc.index(b".}", text) + 1
            change(end, end, b"}")
        elif step % 3 == 1:  # drop the live guard in two steps
            change(guard, text, b"")
            end = doc.index(b"}}\n", guard)
            change(end, end + 1, b"")
        else:  # swap the stream for a recording notice
            change(guard, doc.index(b"}}\n", guard) + 1, b"")
            change(guard, guard, b"Replay available from {archive_%03d}." % i)
        speaker = doc.index(b" with ", room)
        change(speaker, doc.index(b". ", speaker),
               rng.choice((b" hosted by {host_%03d}" % i,
                           b" with {panel_%03d} and {chair_%03d}" % (i, i))))

    # Move a run of sessions, then wrap the programme for confirmed attendees.
    first = rng.randrange(24, 96)
    start = doc.index(b"@if(show_%03d)" % first)
    stop = doc.index(b"@if(show_%03d)" % (first + rng.randrange(5, 13)))
    moved = doc[start:stop]
    change(start, stop, b"")
    target = doc.index(b"@if(show_%03d)" % rng.randrange(112, 144))
    change(target, target, moved)
    change(0, 0, b"@if(confirmed){\n")
    change(len(doc), len(doc), b"}\n")
    return {"template-braces": (initial, scan, merge, edits)}
