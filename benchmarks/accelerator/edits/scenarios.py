"""Predeclared immutable histories and their ordered reductions."""
from __future__ import annotations

import json
from operator import add
from random import Random
from typing import NamedTuple


def line(row):
    return row[0] * row[1]


def receipt(encoded):
    data = json.loads(encoded)
    net = sum(q * price for q, price in data["lines"]) - data["discount"]
    return net + (net * data["tax_bp"] + 5000) // 10000


def ledger(x):
    return x, min(0, x)


def settle(left, right):
    return left[0] + right[0], min(left[1], left[0] + right[1])


def motion(code):
    # Travel first, then turn a multiple of ninety degrees.
    return 1 + (code >> 2), 0, code & 3


def compose(left, right):
    x, y, d = left
    u, v, turn = right
    if d == 1:
        u, v = -v, u
    elif d == 2:
        u, v = -u, -v
    elif d == 3:
        u, v = v, -u
    return x + u, y + v, (d + turn) % 4


def sample(bit):
    return 1, bit, bit, bit


def combine(left, right):
    m, a, b, x = left
    n, c, d, y = right
    return m + n, a + c if a == m else a, b + d if d == n else d, max(x, y, b + c)


def render(row):
    return row + b"\n"


def reading(x):
    return x


class Task(NamedTuple):
    n: int
    changes: int
    project: object
    merge: object
    identity: object


TASKS = {
    "invoice": Task(8192, 64, line, add, 0),
    "receipts": Task(672, 42, receipt, add, 0),
    "balance": Task(16384, 62, ledger, settle, (0, 0)),
    "robot": Task(4096, 52, motion, compose, (0, 0, 0)),
    "monitor": Task(12288, 60, sample, combine, (0, 0, 0, 0)),
    "manifest": Task(1536, 46, render, add, b""),
    "peak": Task(6144, 32, reading, max, -1),
}
SEEDS = (649103, 1297843)


def _item(name, rng):
    r = rng.randrange
    if name == "invoice":
        return r(1, 51), r(1, 50000)
    if name == "receipts":
        data = dict(order=r(1 << 40), discount=r(25), tax_bp=r(1600),
                    lines=[[r(1, 20), r(100, 20000)] for _ in range(r(4, 11))])
        return json.dumps(data, separators=(",", ":"), sort_keys=True).encode("ascii")
    if name == "balance":
        return r(-50000, 50001)
    if name == "robot":
        return r(256)
    if name == "monitor":
        return int(r(10) < 3)
    if name == "manifest":
        return (f'{{"part":"p-{r(1 << 28):07x}","length":{r(5000000)},'
                f'"generation":{r(10000)},"zone":"z{r(10)}"}}').encode("ascii")
    if name == "peak":
        return r(1 << 24)
    raise KeyError(name)


def stream(name, seed, small=False):
    """Return the initial tuple and atomic batches of sequential current-offset edits."""
    task = TASKS[name]
    rng = Random(seed + 1009 * list(TASKS).index(name))

    def draw(n):
        return tuple(_item(name, rng) for _ in range(n))

    initial = rows = draw(97 if small else task.n)
    undo, frames = (), []
    for i in range(16 if small else task.changes):
        n = len(rows)
        if i % 19 == 14:
            frame = ()
        elif name in ("manifest", "monitor", "peak") and i == 9:
            frame = ((0, n, ()),)
        elif i == 10 or i % 17 == 7:
            frame = undo
        elif name == "peak":
            length = (n, 3 * n // 4, n, n // 2)[i % 4]
            start = rng.randrange(n - length + 1)
            frame = ((start, start + length, draw(length)),)
        elif name == "balance":
            width = min(n, (1, 3, 1, n // 2, 1, 64, 1, 16, 1, 8, 2, 128)[i % 12])
            starts = [rng.randrange(n - width + 1) for _ in range(4 if i % 8 == 0 else 1)]
            frame = tuple((a, a + width, draw(width)) for a in starts)
        elif name == "monitor":
            width = min(n, rng.randrange(1, 76))
            if i % 3:
                frame = ((0, width, ()), (n - width, n - width, draw(width)))
            else:
                a = rng.randrange(n - width + 1)
                frame = ((a, a + width, (1,) * width),)
        elif name == "robot":
            a = 0 if i % 11 == 0 else max(0, n - rng.randrange(1, 80))
            b = min(n, a + rng.randrange(1, 25))
            frame = ((a, b, draw(rng.randrange(1, 25))),)
        elif name == "manifest":
            width = min(n, (1, 2, 1, n // 2, 1, 16, 3, 1)[i % 8])
            a = rng.randrange(n - width + 1)
            frame = ((a, a + width, draw(width + (i % 3 - 1))),)
        elif i % 8 == 0:
            # Post new rows and remove two earlier ones in one transaction.
            a = rng.randrange(n - 1)
            frame = ((n, n, draw(3)), (a, a + 2, ()))
        else:
            positions = [rng.randrange(n) for _ in range(6 if i % 9 == 3 else 1)]
            frame = tuple((a, a + 1, draw(1)) for a in positions)
        inverses = []
        for a, b, group in frame:
            inverses.append((a, a + len(group), rows[a:b]))
            rows = rows[:a] + group + rows[b:]
        undo = tuple(reversed(inverses))
        frames.append(frame)
    return initial, tuple(frames)


def snapshots(initial, frames):
    rows = [initial]
    current = initial
    for edits in frames:
        for a, b, data in edits:
            if not 0 <= a <= b <= len(current):
                raise ValueError("invalid current offsets")
            current = current[:a] + data + current[b:]
        rows.append(current)
    return tuple(rows)
