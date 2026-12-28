"""Open service requests by location in a building maintenance journal."""

from random import Random


_SEP = b'\x1e'
_EMPTY = (0, 0, -1, False)


def scan(data):
    """Return mentioned and open masks, the first byte and a pending separator."""
    if not data:
        return _EMPTY
    last = bytearray(64)
    sections = iter(data.split(_SEP))
    next(sections)
    for section in sections:
        if section and section[0] >= 128:
            tag = section[0]
            last[tag & 63] = tag
    mentioned = opened = 0
    for site, tag in enumerate(last):
        if tag:
            bit = 1 << site
            mentioned |= bit
            if tag < 192:
                opened |= bit
    return mentioned, opened, data[0], data.endswith(_SEP)


def merge(a, b):
    """Apply left-hand updates, a possible split header, then right-hand updates."""
    seen, opened, first, pending = a
    later, active, head, tail = b
    if first == -1:
        return b
    if head == -1:
        return a
    if pending and head >= 128:
        bit = 1 << (head & 63)
        seen |= bit
        if head < 192:
            opened |= bit
        else:
            opened &= ~bit
    return seen | later, (opened & ~later) | active, first, tail


class _Board:
    def __init__(self):
        self.previous = b''
        self.answer = _EMPTY

    def apply(self, data):
        if data == self.previous:
            return self.answer
        if not self.previous or not data.startswith(self.previous):
            self.answer = scan(data)
        else:
            # A tag at the start of the append can finish the previous header.
            seen, opened, first, pending = self.answer
            tail = data[len(self.previous) - pending:]
            sections = iter(tail.split(_SEP))
            next(sections)
            for section in sections:
                if section and section[0] >= 128:
                    tag = section[0]
                    bit = 1 << (tag & 63)
                    seen |= bit
                    if tag < 192:
                        opened |= bit
                    else:
                        opened &= ~bit
            self.answer = seen, opened, first, data.endswith(_SEP)
        self.previous = data
        return self.answer


def special():
    return _Board()


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    busy = []
    while len(busy) < 5:
        site = draw(64)
        if site not in busy:
            busy.append(site)
    outstanding = [False] * 64
    requests = (b'bin full', b'restock supplies', b'floor cleaning', b'spill reported')
    completions = (b'area serviced', b'round complete', b'work finished')

    def entry():
        site = busy[draw(5)] if draw(10) < 6 else draw(64)
        close = outstanding[site] and draw(4) != 0
        outstanding[site] = not close
        notes = completions if close else requests
        tag = (192 if close else 128) + site
        return _SEP + bytes([tag]) + b' ' + notes[draw(len(notes))] + b'\n'

    # Empty local view, initial sync, then complete exports from later polls.
    log = [entry() for _ in range(640)]
    snapshots = [b'', b''.join(log)]
    for _ in range(30):
        log.extend(entry() for _ in range(draw(27)))
        if draw(8) == 0:
            i = len(log) - 1 - draw(50)
            log[i] = log[i][:-1] + b' - reviewed\n'
        if len(log) > 840:
            del log[:200]
        snapshots.append(b''.join(log))
    return {'Building maintenance requests by service point': tuple(snapshots)}
