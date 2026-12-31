"""Compact batch fixtures with exact answers for short and long horizons."""

import json


LIMIT = 10**15
M = 10**6


def _encode(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _batch(label, lines, sep=b"\n", final=True):
    raw = sep.join(_encode(job) for job, _ in lines)
    if final:
        raw += sep
    if any(answer is None for _, answer in lines):
        return label, raw, None
    return label, raw, b"".join(_encode(answer) + b"\n" for _, answer in lines)


def _pairs(match=True):
    expr = "sum((x[1]-y[1])*x[2]*y[2]+x[3]*y[3] for x in tasks for y in rates if y[0]==x[0])"
    tasks = ((0, M, M, -1),) * 3 + ((-2, -M, -M, 7), (3, -5, 42, 0))
    rates = ((0, -M, M, 4),) * 2 + ((-2, M, -M, -8), (1, 4, 5, 9))
    # Six copies of 2*M**3 - 4 and one of -2*M**3 - 56.
    if not match:
        rates = rates[-1:]
    return ("sum", expr, {"tasks": tasks, "rates": rates}), 10 * M**3 - 80 if match else 0


def _triangle(n):
    expr = "sum((j-i)*(j+i) for i in range(n) for j in range(i+1))"
    # The row for i sums to i*(i+1)*(1-4*i)/6.
    return ("ranges", expr, {"n": n}), -(n - 1)**2 * n * (n + 1) // 6


def _shear(ticks, x=M, y=-M):
    schedule = (
        ((0, 1, 2), (1, 0, -3)),
        ((1, -1, 5), (0, 1, 7)),
        ((0, 1, -1), (1, 0, 4)),
    )
    job = ("step", "", ((x, y), schedule, ticks))
    # Each full period maps (x, y) to (x + 3, y - x + 14).
    q, r = divmod(ticks, 3)
    x, y = x + 3 * q, y + q * (14 - x) - 3 * q * (q - 1) // 2
    if r == 1:
        x, y = y + 2, x - 3
    elif r == 2:
        x, y = y - x + 10, x + 4
    return job, (x, y)


def _rotations():
    state = tuple(13 * (i - 8) for i in range(16))
    kicks = tuple((-1)**i * (M - 97*i) for i in range(16))
    rows = tuple(tuple(int(j == (i + 1) % 16) for j in range(16)) for i in range(16))
    schedule = tuple(
        tuple(row + (kick if i == 0 else 0,) for i, row in enumerate(rows))
        for kick in kicks
    )
    jobs = []
    for ticks in (15, 16, LIMIT - 1, LIMIT):
        turns, tail = divmod(ticks, 16)
        answer = []
        for i in range(16):
            # Only injections at times congruent to i+ticks-1 land here.
            phase = (i + tail - 1) % 16
            answer.append(state[(i + tail) % 16] + (turns + (phase < tail)) * kicks[phase])
        jobs.append((("step", "", (state, schedule, ticks)), answer))
    return jobs


def _walk(requests):
    nxt = (1, 2, 3, 4, 2, 1, 6, 6)
    cost = (-M, 10, M, -30, M - 1, 17, -M, 0)
    answers = []
    for pos, ticks in requests:
        elapsed = 0
        # At most two edges precede the three-cycle or self-loop.
        while ticks and pos in (0, 1, 5, 7):
            elapsed += cost[pos]
            pos = nxt[pos]
            ticks -= 1
        if pos == 6:
            elapsed -= M * ticks
        elif ticks:
            laps, tail = divmod(ticks, 3)
            elapsed += laps * (2*M - 31)
            for _ in range(tail):
                elapsed += cost[pos]
                pos = nxt[pos]
        answers.append((pos, elapsed))
    return ("walk", "", (nxt, cost, requests)), answers


def cases():
    h = LIMIT
    short = _walk(((0, 0), (0, 1), (0, 2), (7, 0), (5, 3), (4, 2)))
    long = _walk(((0, h), (0, h-1), (4, h-2), (6, h), (7, h), (0, h)))
    mixed = (
        _shear(0), long, _triangle(0), _pairs(), _shear(h), short,
        _triangle(h), _pairs(False), _walk(()), _shear(1), _triangle(2),
    )
    packed = []
    for i in range(32):
        t = i if i % 2 == 0 else h - i // 2
        group = [_triangle(t), _shear(h - t, i, -i), _pairs(i % 3 != 0),
                 _walk(((i % 8, t), ((i+5) % 8, h - t), (i % 8, t)))]
        shift = i % 4
        packed.extend(group[shift:] + group[:shift])
    powers = tuple(((bit + delta) % 8, (1 << bit) + delta)
                   for bit in range(50) for delta in (-1, 0, 1))
    state, matrices, _ = _shear(1)[0][2]
    nxt, cost, queries = short[0][2]
    bad_step = ("step", "", (state, matrices, h + 1)), None
    bad_walk = ("walk", "", (nxt, cost, queries + ((1, -1),))), None
    bad_shape = ("step", "", (state, (((1, 0, 0), (0, 1)),), 0)), None
    bad_range = (_triangle(h + 1)[0], None)
    return (
        _batch("mixed", mixed, b"\r\n", False),
        _batch("packed", packed),
        _batch("rotation", _rotations(), final=False),
        _batch("powers", (_walk(powers), _walk(()), long), b"\r\n"),
        _batch("latestep", (short, _triangle(h), _pairs(), bad_step), final=False),
        _batch("latewalk", (long, _shear(h), _triangle(0), bad_walk), b"\r\n"),
        _batch("shortrow", (bad_shape, short)),
        _batch("overshoot", (_pairs(), bad_range, _shear(3)), b"\r\n", False),
    )
