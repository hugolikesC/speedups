"""Mixed JSON batches with adjacent triangular sums and small state updates."""

import json


def _line(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _valid(label, jobs, sep=b"\n", final=True):
    raw = sep.join(_line(request) for request, _ in jobs)
    output = b"".join(_line(answer) + b"\n" for _, answer in jobs)
    return label, raw + (sep if final else b""), output


def _triangle(n, square=True):
    term = "(i-j)*(i-j)" if square else "j-i"
    source = "sum(" + term + " for i in range(n) for j in range(i+1))"
    product = (n - 1) * n * (n + 1)
    answer = product * n // 12 if square else -product // 6
    return ["ranges", source, {"n": n}], answer


def _update(ticks):
    # The first step swaps the inputs and shifts each by a different offset.
    start = [-1000000, 1000000]
    schedule = [[[0, 1, 1], [1, 0, -2]]]
    states = [start, [1000001, -1000002], [-1000001, 999999]]
    return ["step", "", [start, schedule, ticks]], states[ticks]


def _joined(delta):
    left = [[0, -5, 0, 0], [0, -5 + delta, 0, 0], [1, 7, 0, 0], [-1, 6, 0, 0]]
    right = [[0, 3, 0, 0], [0, -1, 0, 0], [1, 2, 0, 0], [2, 6, 0, 0]]
    source = "sum(x[1]*y[1] for x in a for y in b if x[0]==y[0])"
    return ["sum", source, {"a": left, "b": right}], (-10 + delta) * 2 + 14


def _route(ticks):
    # Even positive ticks leave one last departure from state 1 after full laps.
    pairs = [[0, 0], [0, ticks], [2, 1], [0, ticks], [3, ticks]]
    cost = 1000000 - 3 * ((ticks - 2) // 2) - 4
    visits = [[0, 0], [2, cost], [1, 1], [2, cost], [3, -1000000 * ticks]]
    return ["walk", "", [[1, 2, 1, 3], [1000000, -4, 1, -1000000], pairs]], visits


def cases():
    limit = 10**15
    big = _triangle(limit)
    prior = _triangle(limit - 1)
    one = _update(1)
    match = _joined(0)
    route = _route(limit)
    empty = (["walk", "", [[0], [0], []]], [])

    triangle = _valid("triangle", [prior, one, big, match, route, _update(0), _triangle(0)])
    revisit = _valid("revisit", [match, big, _update(2), _joined(1), _triangle(1),
                                 one, empty, match], b"\r\n", False)
    updates = [_update(i % 3) for i in range(126)]
    capacity = _valid("capacity", [big, *updates, prior], b"\r\n")
    adjacent = [_triangle(n, squared) for n in (0, 1, 2, 3, 11, limit - 1, limit)
                for squared in (True, False)]
    signed = _valid("signed", adjacent, final=False)

    short = _update(1)[0]
    short[2][1][0][1].pop()
    badmatrix = ("badmatrix", b"\n".join(map(_line, [big[0], one[0], short])), None)
    negative = ["walk", "", [[0], [0], [[0, 0], [0, -1]]]]
    badticks = ("badticks", b"".join(_line(job) + b"\r\n" for job in
                                    (route[0], match[0], prior[0], negative)), None)
    overlimit = ("overlimit", _line(_triangle(limit + 1)[0]) + b"\n", None)
    wide = _joined(0)[0]
    wide[2]["b"][0].append(0)
    badwidth = ("badwidth", b"\n".join(map(_line, [wide, one[0], big[0]])), None)
    return triangle, revisit, capacity, signed, badmatrix, badticks, overlimit, badwidth
