"""Ordered replies for repeated jobs and close variants."""

import json


def _line(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _input(jobs, ending, final):
    return ending.join(map(_line, jobs)) + (ending if final else b"")


def _valid(label, pairs, ending, final):
    jobs, answers = zip(*pairs)
    return label, _input(jobs, ending, final), _input(answers, b"\n", True)


def _bill(add):
    data = {
        "orders": ((5, 3, 4, 0), (7, -2, 3, 0), (5, 3, 4, 0), (8, 5, 6, 1)),
        "rates": ((5, -1, 0, 0), (5, 6, 0, 0), (7, 2, 0, 0)),
    }
    # The duplicate order gets both rates. The products sum to 30 - 4
    # and the adjustments sum to four copies of 4 plus one copy of 3.
    if add:
        source = "sum(a[1]*b[1]+a[2] for a in orders for b in rates if b[0]==a[0])"
        return ("sum", source, data), 26 + 19
    source = "sum(a[1]*b[1]-a[2] for a in orders for b in rates if b[0]==a[0])"
    return ("sum", source, data), 26 - 19


def _triangle(n):
    source = "sum(j-i for i in range(n) for j in range(i+1))"
    # Row i contributes minus the ith triangular number.
    return ("ranges", source, {"n": n}), -(n - 1) * n * (n + 1) // 6


def _swaps(ticks, reverse=False):
    a = ((0, 1, 3), (1, 0, -1))
    b = ((0, 1, 5), (1, 0, -8))
    schedule = (b, a) if reverse else (a, b)
    # Swapping twice restores the coordinates with a fixed translation.
    turns, odd = divmod(ticks, 2)
    if reverse:
        x, y = 2 - 5 * turns, -5 + 4 * turns
        if odd:
            x, y = y + 5, x - 8
    else:
        x, y = 2 + 4 * turns, -5 - 5 * turns
        if odd:
            x, y = y + 3, x - 1
    return ("step", "", ((2, -5), schedule, ticks)), (x, y)


def _route(cost, queries):
    # One feeder stop leads to a two-stop shuttle.
    answers = []
    for start, ticks in queries:
        total = 0
        if start == 0 and ticks:
            total = cost[0]
            start = 1
            ticks -= 1
        turns, odd = divmod(ticks, 2)
        total += turns * (cost[1] + cost[2])
        if odd:
            total += cost[start]
            start = 3 - start
        answers.append((start, total))
    return ("walk", "", ((1, 2, 1), cost, queries)), tuple(answers)


def cases():
    limit = 10**15
    fees = (7, -3, 6)
    trips = ((0, 0), (0, 4), (2, 3), (1, 2), (0, 4))
    trip = _route(fees, trips)
    empty = _route(fees, ())
    block = (_bill(False), _swaps(3), empty, _triangle(6),
             _swaps(2), _bill(True), _triangle(0), trip)

    # Shift the position of each reply at every block boundary.
    rotation = tuple(block[(row + col) % 8] for row in range(16) for col in range(8))
    edge = (_triangle(limit), _swaps(limit), trip, _bill(True),
            _bill(False), _swaps(limit, True), _triangle(1), empty)
    mirror = edge + edge[::-1] + edge[:2]
    phases = tuple(_swaps(t, reverse) for t in (0, 1, 2, 3, limit - 1, limit, 1, 0)
                   for reverse in (True, False, True))
    long_trips = ((2, limit), (0, limit), (2, 0), (1, limit - 1), (2, limit))
    costly = _route((-1000000, 999999, 1000000), long_trips)
    routes = (trip, trip, _route(fees, trips[::-1]), empty, costly,
              _route(fees, long_trips), costly, empty, _route((7, -4, 6), trips), trip)

    full = tuple(job for job, _ in rotation)
    next_stop, charges, requests = trip[0][2]
    bad_query = ("walk", "", (next_stop, charges, requests[:-1] + ((0, -1),)))

    kind, source, tables = block[0][0]
    rows = tables["orders"]
    # Even the unmatched order must have exactly four fields.
    bad_row = (kind, source, dict(tables, orders=rows[:-1] + (rows[-1][:-1],)))
    initial, schedule, ticks = block[1][0][2]
    bad_shape = ("step", "", (initial, (schedule[0], schedule[1][:1]), ticks))
    return (
        _valid("rotation", rotation, b"\n", True),
        _valid("mirror", mirror, b"\r\n", False),
        _valid("phases", phases, b"\r\n", True),
        _valid("routes", routes, b"\n", False),
        ("latequery", _input(full[:-1] + (bad_query,), b"\n", False), None),
        ("shortrow", _input(full[:8] + (bad_row,), b"\r\n", True), None),
        ("badmatrix", _input(full[:2] + (bad_shape,) + full[:2], b"\n", True), None),
        ("overfull", _input(full + full[:1], b"\r\n", False), None),
    )
