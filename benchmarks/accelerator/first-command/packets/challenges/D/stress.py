"""Order-sensitive batches for a four-command JSON lines interface."""

import json


def _line(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _batch(label, records, ending, terminated):
    requests, answers = zip(*records)
    raw = ending.join(map(_line, requests)) + (ending if terminated else b"")
    expected = None if None in answers else b"".join(_line(a) + b"\n" for a in answers)
    return label, raw, expected


def cases():
    items = "sum(row[1]*row[2]+row[3] for row in parts)"
    join = "sum(u[1]*v[2]+u[3]-v[3] for u in lots for v in fees if v[0]==u[0])"
    triangle = "sum(j for i in range(n) for j in range(i+1))"
    squares = "sum(i*i for i in range(n))"

    # Each duplicate lot contributes 13 and -9. The other lot has no match.
    tables = {
        "fees": [[2, 0, 5, 1], [2, 0, -2, 2], [8, 0, 2, 1]],
        "lots": [[2, 3, 0, -1], [2, 3, 0, -1], [7, -1, 0, 4]],
    }
    bill = (["sum", join, tables], 8)
    ramp = (["ranges", triangle, {"n": 5}], 20)
    first = [[0, 1, 2], [1, 0, -1]]
    second = [[1, 0, 3], [0, 1, -4]]
    forward = (["step", "", [[6, -3], [first, second], 2]], [2, 1])
    reverse = (["step", "", [[6, -3], [second, first], 2]], [-5, 8])
    route = (["walk", "", [
        [1, 2, 1, 0], [5, -4, 7, -6],
        [[3, 0], [3, 1], [3, 2], [3, 4], [3, 5], [1, 2], [2, 3], [1, 2]],
    ]], [[3, 0], [0, -6], [1, -1], [1, 2], [2, -2], [1, 3], [1, 10], [1, 3]])
    empty = (["walk", "", [[0], [-1], []]], [])

    zigzag = (route, ramp, bill, forward, empty, reverse, bill)
    mirror = (forward, bill, route, ramp, reverse, ramp, route, bill, forward)
    h = 10**15
    extremes = (
        (["ranges", triangle, {"n": 0}], 0),
        (["step", "", [[-1000000], [[[1, 1000000]]], h]], [(h-1)*1000000]),
        (["sum", items, {"parts": []}], 0),
        (["walk", "", [[0], [-1000000], [[0, h], [0, 0]]]], [[0, -h*1000000], [0, 0]]),
        (["ranges", triangle, {"n": h}], (h-1)*h*(h+1)//6),
        (["step", "", [[6, -3], [first, second], 0]], [6, -3]),
        (["step", "", [[6, -3], [first, second], h-1]], [3, 1]),
    )

    # Rotate by one place backwards each round. The first command of
    # each new round repeats the preceding kind with different inputs.
    full = []
    for i in range(32):
        station = i % 2
        cycle = [
            (["sum", items, {"parts": [[i, -3, i+1, -10]]}], -3*(i+1)-10),
            (["ranges", squares, {"n": i+2}], (i+1)*(i+2)*(2*i+3)//6),
            (["step", "", [[i], [[[1, -2]]], i+1]], [-i-2]),
            (["walk", "", [[1, 0], [i+2, -i-3], [[station, 2*i+2], [station, 0]]]],
             [[station, -i-1], [station, 0]]),
        ]
        cut = (-i) % 4
        full.extend(cycle[cut:] + cycle[:cut])

    negative = (["walk", "", [[0], [7], [[0, 3], [0, -1]]]], None)
    narrow = (["sum", items, {"parts": [[1, 2, 3]]}], None)
    unknown = (["other", "", [[0], [4], []]], None)
    missing = (["step", ""], None)
    return (
        _batch("zigzag", zigzag, b"\n", True),
        _batch("mirror", mirror, b"\r\n", False),
        _batch("extremes", extremes, b"\n", False),
        _batch("capacity", full, b"\r\n", True),
        _batch("latewalk", full[:-1] + [negative], b"\n", False),
        _batch("latewidth", (*zigzag, narrow), b"\r\n", True),
        _batch("unknown", (bill, unknown, route, forward, ramp), b"\n", True),
        _batch("missing", (missing, ramp, route, bill, reverse), b"\r\n", False),
    )
