"""Count completed maintenance log entries from full dashboard polls."""

from random import Random


_TAGS = (b'NEW\t', b'WRK\t', b'HLD\t', b'FIX\t')
_WIDTH = 4


def scan(data):
    """Return four event counts plus bounded context for joining fragments."""
    first = data.find(b'\n')
    if first < 0:
        return (0, 0, 0, 0), data[:_WIDTH], None
    head = data[:min(first, _WIDTH)]
    last = data.rfind(b'\n')
    # Starting at a newline excludes the first line. Ending before the last
    # newline excludes the unfinished line that follows it.
    counts = tuple((head == tag) + data.count(b'\n' + tag, 0, last)
                   for tag in _TAGS)
    return counts, head, data[last + 1:last + 1 + _WIDTH]


def merge(a, b):
    """Only the first complete line on the right can change classification."""
    left, head, tail = a
    right, start, end = b
    if end is None:
        if tail is None:
            return left, (head + start)[:_WIDTH], None
        return left, head, (tail + start)[:_WIDTH]
    joined = ((head if tail is None else tail) + start)[:_WIDTH]
    counts = tuple(x + y - (start == tag) + (joined == tag)
                   for x, y, tag in zip(left, right, _TAGS))
    return counts, joined if tail is None else head, end


class _Poll:
    def __init__(self):
        self.previous = b''
        self.answer = scan(b'')

    def apply(self, data):
        old = self.previous
        if data == old:
            return self.answer
        if old and len(data) > len(old) and data.startswith(old):
            result = merge(self.answer, scan(data[len(old):]))
        else:
            result = scan(data)
        self.previous = data
        self.answer = result
        return result


def special():
    return _Poll()


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    tasks = ('paint touch-up', 'drawer runners', 'ceiling tile',
             'blind repair', 'lamp replacement', 'carpet patch',
             'leaking tap', 'loose shelf')
    active = []
    ticket = 1000 + draw(3000)
    minute = 0

    def entry():
        nonlocal ticket, minute
        minute += 1 + draw(25)
        if not active or draw(3) == 0:
            ticket += 1
            wing = 'ABCD'[draw(4)]
            room = 100 * (1 + draw(8)) + 1 + draw(35)
            task = tasks[draw(len(tasks))]
            detail = f'{ticket:05d}\t{wing}-{room}\t{task}\n'.encode('ascii')
            tag = b'NEW\t'
            active.append((detail, False))
        else:
            i = draw(len(active))
            detail, working = active[i]
            if not working:
                tag = b'WRK\t'
                active[i] = detail, True
            elif draw(5) == 0:
                tag = b'HLD\t'
                active[i] = detail, False
            else:
                tag = b'FIX\t'
                active.pop(i)
        return tag + (b'%06d\t' % minute) + detail

    log = bytearray()
    for _ in range(480 + draw(80)):
        log.extend(entry())

    rotation = 39 + draw(5)
    upload = 2 + draw(4)
    pending = b''
    snapshots = []
    for poll in range(48):
        if poll == rotation:
            log.clear()
            upload = poll + 1 + draw(2)
        elif pending:
            log.extend(pending)
            pending = b''
        elif poll == upload:
            line = entry()
            if poll + 1 != rotation and draw(3) == 0:
                cut = 1 + draw(len(line) - 1)
                line, pending = line[:cut], line[cut:]
            log.extend(line)
            upload = poll + 3 + draw(5)
        snapshots.append(bytes(log))
    return {'Building maintenance activity log': tuple(snapshots)}
