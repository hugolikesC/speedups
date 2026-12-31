"""Batch controls with late state and matrix faults."""

import json


def _encode(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _batch(label, records, newline=b"\n", final=True):
    raw = newline.join(_encode(job) for job, _ in records)
    if final:
        raw += newline
    expected = None
    if all(answer is not None for _, answer in records):
        expected = b"".join(_encode(answer) + b"\n" for _, answer in records)
    return label, raw, expected


def _wide(ticks, defect=""):
    width = 17 if defect == "overwide" else 16
    state = [i - 7 for i in range(width)]
    state[0], state[-1] = -1000000, 1000000
    shifts = [(k + 1) * (1 if k % 2 == 0 else -1) for k in range(16)]
    shifts[0], shifts[-1] = 1000000, -1000000
    schedule = []
    for k, jump in enumerate(shifts):
        matrix = []
        for i in range(width):
            row = [0] * (width + 1)
            row[i] = 1
            if i == k:
                row[-1] = jump
            matrix.append(row)
        schedule.append(matrix)

    if defect == "overflow":
        state[-1] += 1
    elif defect == "nullentry":
        state[-1] = None
    elif defect == "lostoffset":
        schedule[-1][-1].pop()

    answer = None
    if not defect:
        # Only phase k changes field k, once in each complete roster.
        rounds, tail = divmod(ticks, 16)
        answer = [x + shifts[k] * (rounds + int(k < tail)) for k, x in enumerate(state)]
    return ["step", "", [state, schedule, ticks]], answer


def _prefix():
    # Reflection around 3/2 is its own inverse.
    return tuple(
        (["step", "", [[i - 58], [[[-1, 3]]], i]], [61 - i if i % 2 else i - 58])
        for i in range(127)
    )


def cases():
    table = "sum(row[1] * cue[2] + row[3] for row in bins for cue in calls if cue[0] == row[0])"
    spans = "sum((i - j + 1) * 3 - 2 for i in range(n) for j in range(i + 1))"
    bins = [[1, 3, 0, -2], [1, 3, 0, -2], [2, -4, 1, 5], [3, 0, 0, 9]]
    calls = [[1, 0, 4, 1], [2, 0, -2, 1], [1, 0, -1, 0]]
    pairs = (["sum", table, {"bins": bins, "calls": calls}], 5 + 5 + 13)
    miss = (["sum", table, {"bins": bins, "calls": [[9, 1, 1, 1]]}], 0)
    runs = (["ranges", spans, {"n": 4}], 3 * 20 - 2 * 10)
    empty = (["ranges", spans, {"n": 0}], 0)

    # Two exchanges together increase each balance by one.
    ticks = 10**15 - 1
    half = ticks // 2
    swap = (["step", "", [[9, -4], [[[0, 1, 2], [1, 0, -1]]], ticks]],
            [half - 2, half + 8])
    rotate = [[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 1]]
    shift = [[1, 0, 0, 2], [0, -1, 0, 0], [0, 0, 1, -3]]
    partial = (["step", "", [[3, -2, 5], [rotate, shift], 3]], [-5, 1, 1])

    queries = [[0, 0], [1, 5], [0, 4], [3, 10**15], [1, 5]]
    walk = (["walk", "", [[1, 2, 1, 3], [5, -7, 3, -1000000], queries]],
            [[0, 0], [2, -15], [2, -6], [3, -(10**21)], [2, -15]])
    no_queries = (["walk", "", [[0], [1000000], []]], [])
    first = (pairs, runs, swap, walk)
    second = (no_queries, partial, miss, empty, pairs)
    prefix = _prefix()

    return (
        _batch("exchange", first),
        _batch("partial", second, b"\r\n", False),
        _batch("wide", (_wide(10**15 - 5), _wide(0)), b"\r\n"),
        _batch("fullbatch", prefix + (_wide(0),), final=False),
        _batch("overflow", prefix + (_wide(0, "overflow"),), final=False),
        _batch("overwide", first + (_wide(1, "overwide"),)),
        _batch("nullentry", second + (_wide(0, "nullentry"),), b"\r\n", False),
        _batch("lostoffset", (runs, partial, _wide(1, "lostoffset")), b"\r\n"),
    )
