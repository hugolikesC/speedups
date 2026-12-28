"""Plan a library print run from successive snapshots of its dispatch queue."""

from random import Random


SHELF, HOLD, ROOM = b"SHR"


def label():
    return "Library print queue and late room booking allowance"


def inputs(seed):
    rng = Random(seed)

    def jobs(n):
        return bytes(rng.choices(b"SHR", weights=(38, 56, 6), k=n))

    # One run under review, with insertions, cancellations and corrections.
    queue = jobs(rng.randint(3600, 4500))
    local = [queue]
    for _ in range(17):
        at = rng.randrange(len(queue) + 1)
        remove = rng.randrange(8)
        packet = jobs(rng.randrange(8))
        queue = queue[:at] + packet + queue[at + remove:]
        local.append(queue)

    # A series of separate dispatch runs with different job mixes and orders.
    turnover = tuple(jobs(rng.randint(3100, 5000)) for _ in range(18))
    return {"local": (1000, tuple(local)), "turnover": (1000, turnover)}


def _plan(stock, free, sheets):
    """Return required sheets, trailing panels, action and action quantity."""
    if sheets > stock:
        return sheets, free, "refill", sheets - stock
    extra = 2 * (stock - sheets) + free // 4
    return sheets, free, "accept" if extra else "close", extra


def direct(payload):
    stock, frames = payload
    replies = []
    for queue in frames:
        # Absolute panel offset including gaps. Holds and booking signs
        # start at a row boundary, and a sign needs two rows on one sheet.
        cursor = 0
        for job in queue:
            if job == HOLD:
                cursor += (cursor & 1) + 2
            elif job == SHELF:
                cursor += 1
            else:
                cursor += cursor & 1
                if cursor % 8 == 6:
                    cursor += 2
                cursor += 4
        sheets = (cursor + 7) // 8
        replies.append(_plan(stock, sheets * 8 - cursor, sheets))
    return tuple(replies)


def _press(engine):
    # State is the free tail of the open sheet. Zero also describes an
    # empty press. Each transition is charged one if it opens a new sheet.
    table = []
    weights = []
    for free in range(8):
        after = bytearray(256)
        charge = [0] * 256
        for job, panels in ((SHELF, 1), (HOLD, 2), (ROOM, 4)):
            available = free if job == SHELF else free - free % 2
            if available < panels:
                charge[job] = 1
                available = 8
            after[job] = available - panels
        table.append(bytes(after))
        weights.append(tuple(charge))
    return engine.scan(tuple(table), tuple(weights), start=0)


def integrated(engine, payload):
    stock, frames = payload
    press = _press(engine)
    snapshots = iter(frames)
    old = next(snapshots)
    replies = [_plan(stock, *press.apply(old))]
    for new in snapshots:
        a, b, p, q = engine.bounds(old, new)
        free, sheets = press.edit(a, b, new[p:q])
        replies.append(_plan(stock, free, sheets))
        old = new
    return tuple(replies)
