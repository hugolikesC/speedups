"""Dense integer schedules with compact and spaced JSON spellings."""

import json


def _compact(document):
    return json.dumps(document, separators=(",", ":")).encode("ascii")


def _full(palette, ticks):
    def entry(i):
        return palette[(i + i // 13 + i // 71) % len(palette)]

    state = [entry(i) for i in range(16)]
    schedule = [
        [[entry(16 + (16*m + r)*17 + c) for c in range(17)] for r in range(16)]
        for m in range(16)
    ]
    return [state, schedule, ticks]


def cases():
    tiny = [[0], [[[0, 0]]], 0]
    dense = _full(range(10), 7)
    signed = _full((-1000000, 1000000, -999999, 999999, -10, 11, -1), 10**15)
    compact = _compact(dense)
    # The last two commas precede the final coefficient and the tick count.
    head, cell, ticks = compact.rsplit(b",", 2)
    leading = head + b",0" + cell + b"," + ticks
    wide = head + b",8," + cell + b"," + ticks

    spaced = [[0, -7], [[[1, 0, -2], [0, 1, 3]]], 0]
    start = b" \n[ [ -0 ,\t-7 ] , [ [ [ 1, -0, -2 ], [ 0, 1, 3 ] ] ],"
    end = b"-0 ]\r\n"
    gap = 128 * 1024 - len(start) - len(end)
    padded = start + (b" \r\n\t" * ((gap + 3) // 4))[:gap] + end
    overflow = b"[[0],[[[0,0]]],1" + b"0" * 500 + b"1]"

    return (
        ("tiny", b"[[0],[[[0,0]]],0]", tiny),
        ("dense", compact, dense),
        ("signed", _compact(signed), signed),
        ("padded", padded, spaced),
        ("clipped", compact[:-1], None),
        ("leading", leading, None),
        ("wide", wide, None),
        ("overflow", overflow, None),
    )
