"""Distinguish zero jobs, zero tables, zero rows and a row of zeros."""

from json import dumps


def _encode(records, line_end=b"\n", final=True):
    lines = (dumps(row, separators=(",", ":")).encode("ascii") for row in records)
    return line_end.join(lines) + (line_end if final else b"")


def _lots(rows):
    return ["sum", "sum(x[0]*x[1]+x[2]-x[3]+7 for x in lots)", {"lots": rows}]


def _join(lots, bids):
    source = "sum(x[0]*y[0]+x[2]-y[3] for x in lots for y in bids if y[1]<=x[1])"
    return ["sum", source, {"lots": lots, "bids": bids}]


def _range(n):
    return ["ranges", "sum(j+1 for i in range(n) for j in range(i+1))", {"n": n}]


def _step(ticks):
    phases = [[[0, 1, 3], [1, 0, -2]], [[1, 0, 4], [0, 1, -3]]]
    return ["step", "", [[4, -6], phases, ticks]]


def _walk(queries):
    return ["walk", "", [[1, 0, 1], [3, -7, 0], queries]]


def cases():
    lots = [[4, 2, 5, 0], [4, 2, 5, 0], [-3, 0, -2, 0]]
    bids = [[-2, 2, 0, -1], [5, 0, 0, 3]]
    walk = _walk([[2, 0], [2, 3], [1, 2], [2, 3], [0, 1]])
    empty = [_lots([]), _range(0), _step(0), _walk([])]
    joined = [_join(lots, []), walk, _join(lots, bids), _step(3),
              _join([], bids), _range(5), _join(lots, bids)]
    # The two identical lots contribute 20 each. The third contributes -20.
    journeys = [[2, 0], [1, -4], [1, -4], [1, -4], [1, 3]]
    replies = [0, journeys, 20, [2, -1], 0, 35, 20]

    extreme = [1000000, -1000000, -1000000, 1000000]
    block = [_lots([]), _lots([extreme, extreme]), _lots([]), _lots([[3, 4, -2, 1]])]
    totals = [0, -2_000_003_999_986, 0, 16]
    missing = ["sum", _lots([])[1], {}]
    badrow = [walk, _range(5), _lots([]), _lots([[]])]
    blank = _encode([_step(0), _join(lots, bids)]) + b"\n"
    return (
        ("emptywork", _encode(empty, final=False), _encode([0, 0, [4, -6], []])),
        ("joinsides", _encode(joined, b"\r\n"), _encode(replies)),
        ("zerorow", _encode([_lots([[0, 0, 0, 0]])]), b"7\n"),
        ("fullbatch", _encode(block * 32), _encode(totals * 32)),
        ("noinput", b"", None),
        ("notables", _encode([missing]), None),
        ("emptyrow", _encode(badrow, b"\r\n", final=False), None),
        ("blankend", blank, None),
    )
