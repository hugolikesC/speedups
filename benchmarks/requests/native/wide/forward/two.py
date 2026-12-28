"""Earliest free quarter-hour in aligned booking windows across meeting rooms."""

from random import Random

ROOMS = 112
SLOTS = 64
NODES = 2 * SLOTS - 1


def _compute(q, read, ask):
    room, node = divmod(q, NODES)
    # Reverse heap numbering puts both children below the parent.
    heap = NODES - node
    if heap >= SLOTS:
        slot = heap - SLOTS
        return slot if read(room * SLOTS + slot) == b"F" else None
    left = q - heap
    available = ask(left)
    return ask(left - 1) if available is None else available


def _calendar(rng, day):
    for room in range(ROOMS):
        start = rng.randrange(5)
        end = rng.randrange(50, SLOTS + 1)
        for slot in range(SLOTS):
            if (room + day) % 13 == 0 or slot < start or slot >= end:
                yield None
            else:
                yield rng.choice((b"B", b"B", b"H", b"F", b"F"))


def cases(seed):
    rng = Random(seed)
    initial = tuple(_calendar(rng, 0))
    frames = []
    # A dashboard shows different windows for different rooms.
    spans = (64,) + (32,) * 3 + (16,) * 10 + (8,) * 18 + (4,) * 10
    for t in range(80):
        if t and t % 10 == 0:
            edits = dict(enumerate(_calendar(rng, t // 10)))
        else:
            edits = {rng.randrange(len(initial)): rng.choice((b"F", b"B", b"H", None))
                     for _ in range(rng.randrange(3, 21))}
        queries = []
        for room, span in zip(rng.sample(range(ROOMS), len(spans)), spans):
            blocks = SLOTS // span
            heap = blocks + rng.randrange(blocks)
            queries.append((room + 1) * NODES - heap)
        frames.append((edits, tuple(queries + queries[-4:])))
    return {"rooms": (initial, ROOMS * NODES, _compute, frames)}


def _window(node):
    heap = NODES - node
    layer = 1 << (heap.bit_length() - 1)
    span = SLOTS // layer
    return ((1 << span) - 1) << ((heap - layer) * span)


_WINDOWS = tuple(_window(node) for node in range(NODES))


class _Availability:
    def __init__(self, initial):
        self.open = [0] * ROOMS
        for i, value in enumerate(initial):
            if value == b"F":
                self.open[i // SLOTS] |= 1 << (i % SLOTS)

    def clear(self):
        # The free masks are the current schedule. There is no answer cache.
        pass

    def apply(self, edits, requests):
        masks = self.open
        for i, value in edits.items():
            room, slot = divmod(i, SLOTS)
            if value == b"F":
                masks[room] |= 1 << slot
            else:
                masks[room] &= ~(1 << slot)
        result = []
        for q in requests:
            room, node = divmod(q, NODES)
            available = masks[room] & _WINDOWS[node]
            result.append((available & -available).bit_length() - 1 if available else None)
        return tuple(result)


def special(initial, count, compute):
    """Trusted room implementation with one 64-bit availability set per room."""
    return _Availability(initial)
