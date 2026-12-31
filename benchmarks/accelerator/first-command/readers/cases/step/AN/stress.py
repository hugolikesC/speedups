"""Distinguish explicit zero values from omitted input in short and full files."""

import json


def cases():
    full = [
        [[int(col == row) for col in range(16)] + [day - row] for row in range(16)]
        for day in range(16)
    ]
    full[-1][-1] = [0] * 17
    values = [[0] * 16, full, 0]
    raw = json.dumps(values, indent=5).encode("ascii").rjust(128 * 1024)

    # Blank only the contents of the last row, retaining both brackets
    # and every byte position outside the row.
    start = raw.rindex(b"[") + 1
    end = raw.index(b"]", start)
    hollow = raw[:start] + b" " * (end - start) + raw[end:]

    return (
        ("idle", b"[[0],[[[0,0]]],0]", [[0], [[[0, 0]]], 0]),
        ("signed", b" \t[ [-0], [ [ [1, -0] ] ],\r\n -0 ]\t", [[0], [[[1, 0]]], 0]),
        (
            "limits",
            b"[[-1000000,1000000],[[[0,1,-1000000],[1,0,1000000]]],1000000000000000]",
            [[-1000000, 1000000], [[[0, 1, -1000000], [1, 0, 1000000]]], 10**15],
        ),
        ("full", raw, values),
        ("empty", b"[[0],[],0]", None),
        ("missing", b"[[0],,0]", None),
        ("pair", b"[[0],[[[0,0]]]]", None),
        ("hollow", hollow, None),
    )
