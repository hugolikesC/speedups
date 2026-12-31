"""Input documents for checking zero tokens in integer schedules."""

import json


def _full():
    state = list(range(-8, 8))
    schedule = [
        [[int(i == j) for j in range(16)] + [16 * step + i - 128]
         for i in range(16)]
        for step in range(16)
    ]
    prefix = json.dumps([state, schedule], separators=(",", ":")).encode("ascii")[:-1] + b","
    raw = prefix + b" " * (128 * 1024 - len(prefix) - 3) + b"-0]"
    return raw, [state, schedule, 0]


def cases():
    full, answer = _full()
    spaced = (
        b"\t[\r\n [-1000000, 1000000 ],\n [ [[1,-0,-1],[-0,1,1000000]],\r\n"
        b"\t [[0,-1,-1000000], [1,0,-0]] ], 1000000000000000 ]\r\n"
    )
    return (
        ("idle", b"[[0],[[[0,0]]],0]", [[0], [[[0, 0]]], 0]),
        ("signed", b"[[-0],[[[-0,-0]]],-0]", [[0], [[[0, 0]]], 0]),
        ("spaced", spaced, [
            [-1000000, 1000000],
            [[[1, 0, -1], [0, 1, 1000000]], [[0, -1, -1000000], [1, 0, 0]]],
            1000000000000000,
        ]),
        ("full", full, answer),
        ("doubled", b"[[00],[[[0,0]]],0]", None),
        ("extended", b"[[-0],[[[-0,-" + b"0" * 65536 + b"]]],-0]", None),
        ("padded", full[:-3] + b"01]", None),
        ("overflow", b"[[-1" + b"0" * 512 + b"],[[[0,0]]],0]", None),
    )
