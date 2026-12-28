"""Decide whether a preview worker can take an extra shot after a revised queue."""

from itertools import groupby
from random import Random


_BLOCK = 65536


def label():
    return "Animation preview queue and background uploads"


def _jobs(pick, count):
    jobs = bytearray()
    while len(jobs) < count:
        length = min(count - len(jobs), 40 + pick(81))
        atlas = 1 + pick(15) if pick(10) else 0
        size = 2 + pick(12)
        jobs.extend((atlas << 4) + size + pick(5) - 2 for _ in range(length))
    return bytes(jobs)


def _revise(pick, queue):
    action = pick(8)
    if action == 0:
        return queue
    if action == 1:
        return queue + _jobs(pick, 8 + pick(25))
    if action == 2:
        remove, insert = 0, 1 + pick(32)
    elif action == 3:
        remove, insert = 1 + pick(32), 0
    else:
        remove = insert = 1 + pick(80)
    start = pick(len(queue) - remove + 1)
    return queue[:start] + _jobs(pick, insert) + queue[start + remove:]


def _proposal(pick, queue):
    # Allowances vary in 64 MiB increments and are recorded in blocks.
    bundle = (24 + pick(121)) * 1048576 + pick(1048576)
    return queue, 1 + pick(15), bundle, (28 + pick(13)) * 1024


def inputs(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Slot zero has no background. Other slots hold padded atlas packages.
    sizes = (0,) + tuple(80 + pick(113) for _ in range(15))
    queue = _jobs(pick, 3100 + pick(241))
    local = [_proposal(pick, queue)]
    for _ in range(15):
        queue = _revise(pick, queue)
        local.append(_proposal(pick, queue))
    turnover = tuple(_proposal(pick, _jobs(pick, 2600 + pick(1201))) for _ in range(16))
    return {"local": (sizes, tuple(local)), "turnover": (sizes, turnover)}


def _decide(sizes, quota, resident, used, atlas, bundle):
    extra = (bundle + _BLOCK - 1) // _BLOCK
    if atlas != resident:
        extra += sizes[atlas]
    if used > quota:
        action = "split"
    elif used + extra > quota:
        action = "defer"
    else:
        action = "append"
    return used, resident, extra, action


def direct(payload):
    sizes, frames = payload
    foreground = bytes(range(1, 17)) * 16
    background = bytes(code >> 4 for code in range(256))
    transparent = bytes(range(16))
    replies = []
    for queue, atlas, bundle, quota in frames:
        used = sum(queue.translate(foreground))
        active = queue.translate(background, transparent)
        used += sum(sizes[slot] for slot, _ in groupby(active))
        resident = active[-1] if active else 0
        replies.append(_decide(sizes, quota, resident, used, atlas, bundle))
    return tuple(replies)


def integrated(engine, payload):
    sizes, frames = payload
    # A block of 16 consecutive codes shares one atlas and differs only
    # in foreground size. A transparent job keeps the resident atlas.
    opaque = bytes(code >> 4 for code in range(16, 256))
    table = tuple(bytes([s]) * 16 + opaque for s in range(16))
    plain = tuple(range(1, 17))
    cold = tuple(size + units for size in sizes for units in plain)
    # Waive the reload cost for the sixteen codes using the resident atlas.
    weights = tuple(cold[:offset] + plain + cold[offset + 16:]
                    for offset in range(0, 256, 16))
    scan = engine.scan(table, weights, start=0)
    previous = None
    replies = []
    for queue, atlas, bundle, quota in frames:
        if previous is None:
            resident, used = scan.apply(queue)
        else:
            a, b, p, q = engine.bounds(previous, queue)
            resident, used = scan.edit(a, b, queue[p:q])
        previous = queue
        replies.append(_decide(sizes, quota, resident, used, atlas, bundle))
    return tuple(replies)
