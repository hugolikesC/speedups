"""Backlog totals from complete snapshots of a factory dispatch report."""

from random import Random


_STATES = b"NRH"
_EDGE = 21  # One byte less than a complete work order


def _totals(data):
    """Count complete open records and sum remaining units by status."""
    if len(data) <= _EDGE:
        return (0, 0, 0, 0)
    count = 0
    units = [0, 0, 0]
    rows = iter(data.split(b"WO#"))
    next(rows)
    for row in rows:
        if (len(row) < 19 or row[18] != 10 or row[6] != 32
                or row[8] != 32 or row[13] != 32):
            continue
        status = _STATES.find(row[7])
        ordered, done = row[9:13], row[14:18]
        if status < 0 or not (row[:6].isdigit() and ordered.isdigit() and done.isdigit()):
            continue
        left = int(ordered) - int(done)
        if left > 0:
            count += 1
            units[status] += left
    return count, units[0], units[1], units[2]


def scan(data):
    return _totals(data), data[:_EDGE], data[-_EDGE:]


def merge(a, b):
    left, first, tail = a
    right, head, last = b
    across = _totals(tail + head)
    combined = tuple(x + y + z for x, y, z in zip(left, right, across))
    return combined, (first + head)[:_EDGE], (tail + last)[-_EDGE:]


class _Dispatch:
    def __init__(self):
        self.previous = self.reply = None
        self.pages = {}

    def apply(self, data):
        if data == self.previous:
            return self.reply

        # A form feed cannot occur within a valid record.
        old = self.pages
        current = {}
        orders = normal = rush = held = 0
        for page in data.split(b"\f"):
            part = old.get(page) or current.get(page)
            if part is None:
                part = _totals(page)
            current[page] = part
            n, x, y, z = part
            orders += n
            normal += x
            rush += y
            held += z

        self.pages = current
        self.previous = data
        self.reply = (orders, normal, rush, held), data[:_EDGE], data[-_EDGE:]
        return self.reply


def special():
    return _Dispatch()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    serial = 100000 + pick(700000)

    def release(existing=False):
        nonlocal serial
        serial += 1
        size = 20 + 5 * pick(197)
        state = pick(20)
        status = 2 if state == 0 else 1 if state < 4 else 0
        completed = pick(size) if existing and pick(3) == 0 else 0
        return [serial, status, size, completed]

    def update(queue):
        ticket = queue[pick(len(queue))]
        if ticket[1] == 2:
            ticket[1] = 0
        elif pick(6) == 0:
            ticket[1] = 1 + pick(2)
        else:
            ticket[3] = min(ticket[2], ticket[3] + 1 + pick(120))

    centers = [[release(True) for _ in range(24 + pick(9))] for _ in range(18)]
    snapshots = []

    def capture():
        pages = []
        for number, queue in enumerate(centers, 1):
            heading = b"WORK CENTER %02d\n" % number
            lines = (b"WO#%06d %c %04d %04d\n" % (ident, _STATES[state], size, done)
                     for ident, state, size, done in queue)
            pages.append(heading + b"".join(lines))
        snapshots.append(b"\f".join(pages))

    capture()
    for staffing in (18, 11, 6):
        active = sorted(range(len(centers)), key=lambda _: draw())[:staffing]
        for queue in centers:
            queue[:] = [job for job in queue if job[3] < job[2]]
        for i in active:
            centers[i].extend(release() for _ in range(1 + pick(4)))
        capture()

        # Local corrections, quiet polling, then batches from shop terminals.
        focus = centers[active[pick(staffing)]]
        for _ in range(4 + pick(3)):
            update(focus)
            capture()
        for _ in range(2 + pick(2)):
            if pick(4) == 0:
                update(centers[active[pick(staffing)]])
            capture()
        for _ in range(2 + pick(3)):
            for i in active:
                for _ in range(1 + pick(4)):
                    update(centers[i])
            capture()

    return {"Factory work orders across three shifts": tuple(snapshots)}
