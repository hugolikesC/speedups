"""Search requests from a workshop's archived maintenance label spool."""

from random import Random


_MACHINES = (b"PUMP", b"LATHE", b"MILL", b"PRESS", b"FAN")
_TASKS = (b"CHECK", b"ALIGN", b"INSPECT", b"GREASE", b"TEST RUN", b"REFIT")
_STATES = (b"OPEN", b"HOLD", b"COMPLETE")


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("expected a nonempty archive and a nonnegative request count")

    rng = Random(seed)
    ticket = rng.randrange(65536)
    spool = bytearray()
    cards = []
    while len(spool) < n:
        if not cards or rng.randrange(3) == 0:
            asset = rng.choice(_MACHINES) + b"-%03d" % rng.randint(1, 24)
        task = rng.choice(_TASKS)
        state = rng.choice(_STATES)
        label = (ticket.to_bytes(2, "little") + b"ASSET " + asset
                 + b"\r\nTASK " + task + b"\r\nSTATUS " + state + b"\r\n")
        spool.extend(label.ljust(64, b"\x00"))
        cards.append((asset, task, state))
        ticket = (ticket + 1) % 65536
    data = bytes(spool[:n])

    requests = []
    while len(requests) < q:
        index = rng.randrange(len(cards))
        asset, task, state = cards[index]
        start = index * 64
        stop = min(n, start + 64)
        cursor = rng.randint(start, stop)
        selection_end = min(stop, cursor + rng.randint(1, 32))

        left = rng.randint(0, n // 4)
        right = n - rng.randint(0, n // 4)
        offset = rng.randrange(left, right)
        fragment = data[offset:min(right, offset + rng.randint(1, 64))]
        foreign_tag = b"CRANE-%03d" % rng.randint(1, 24)

        searches = [
            (0, n, asset),
            (left, right, foreign_tag),
            (left, right, fragment),
            (start, stop, task),
            (start, stop, b"\x00" * rng.randint(2, 5)),
            (cursor, selection_end, state),
        ]
        rng.shuffle(searches)
        requests.extend(searches[:q - len(requests)])

    return data, tuple(requests)
