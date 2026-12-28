"""Count ticket states on a rotating customer support dashboard."""

from operator import itemgetter
from random import Random


_NAME = "Customer support queue status across changing departments"
_EMPTY = (0, 0, 0, 0, 0, None, False)
_NEW, _ASSIGNED, _WAITING, _ESCALATED = b"NAWE"


def scan(data):
    """Return row count, four status counts, first byte and open-tail flag."""
    if not data:
        return _EMPTY
    head = data[0]
    open_tail = data[-1] != 10
    return (data.count(b"\n") + open_tail,
            data.count(b"\nN") + (head == _NEW),
            data.count(b"\nA") + (head == _ASSIGNED),
            data.count(b"\nW") + (head == _WAITING),
            data.count(b"\nE") + (head == _ESCALATED),
            head, open_tail)


def merge(a, b):
    """Join adjacent summaries, removing one false row start if necessary."""
    if not a[0]:
        return b
    if not b[0]:
        return a
    continuation = b[5] if a[6] else None
    return (a[0] + b[0] - a[6],
            a[1] + b[1] - (continuation == _NEW),
            a[2] + b[2] - (continuation == _ASSIGNED),
            a[3] + b[3] - (continuation == _WAITING),
            a[4] + b[4] - (continuation == _ESCALATED),
            a[5], b[6])


class _Dashboard:
    """Extract a compact status column from each new complete export."""

    __slots__ = ("first", "previous", "answer")

    def __init__(self):
        self.first = itemgetter(0)
        self.previous = b""
        self.answer = _EMPTY

    def apply(self, data):
        if data == self.previous:
            return self.answer
        if data:
            lines = data.split(b"\n")
            # Empty rows count toward the total but have no status.
            tags = bytes(map(self.first, filter(None, lines)))
            trailing_break = not lines[-1]
            answer = (len(lines) - trailing_break,
                      tags.count(_NEW), tags.count(_ASSIGNED),
                      tags.count(_WAITING), tags.count(_ESCALATED),
                      data[0], not trailing_break)
        else:
            answer = _EMPTY
        self.previous, self.answer = data, answer
        return answer


def special():
    return _Dashboard()


def cases(seed):
    draw = Random(seed).random
    topics = (b"assembly guide", b"replacement part", b"finish options",
              b"delivery update", b"size question", b"change quantity")
    channels = (b"web", b"chat", b"email")
    ticket = 100000 + int(draw() * 500000)
    snapshots = []
    for department in (b"desks", b"chairs", b"lamps", b"shelves", b"storage"):
        # Changing departments replaces the whole view. Within a department
        # surviving tickets keep their queue order as older issues close.
        queue = []
        typical = 360 + int(draw() * 220)
        for poll in range(6):
            remaining = []
            close_fraction = 0.32 + 0.25 * draw()
            for row in queue:
                if draw() < close_fraction:
                    continue
                if draw() < 0.45:
                    status = (b"A", b"A", b"W", b"E")[int(draw() * 4)]
                    row = status + row[1:]
                remaining.append(row)
            queue = remaining
            target = typical + int(draw() * 81) - 40
            while len(queue) < target:
                ticket += 1
                choices = b"NNAAWWE" if poll == 0 else b"NNNNNAE"
                tag = choices[int(draw() * len(choices))]
                channel = channels[int(draw() * len(channels))]
                topic = topics[int(draw() * len(topics))]
                queue.append(b"%c\t%d\t%s\t%s\t%s\n" %
                             (tag, ticket, department, channel, topic))
            snapshots.append(b"".join(queue))
    # Handing all remaining tickets to the next shift clears the local view.
    snapshots.append(b"")
    return {_NAME: tuple(snapshots)}
