"""Complete byte documents for reading integer schedules."""

import json


def _gap(size):
    return (b"\r\n \t" * ((size + 3) // 4))[:size]


def cases():
    tiny = b"[[0],[[[0,0]]],0]"
    mixed = (
        b" \r[\n [ -0,\t1000000 ]\r,\t[\n"
        b"  [ [1 , -1, 0 ],\r\n [ -1000000, 2 , -0 ] ],"
        b"\r[ [10,0,-6],\t[-1,-2,3] ]\n ]\t,\n-0 \r]\t "
    )
    two = [[0, 1000000], [[[1, -1, 0], [-1000000, 2, 0]],
                          [[10, 0, -6], [-1, -2, 3]]], 0]

    state = list(range(-8, 8))
    schedule = [
        [[17 * phase + 3 * row - 5 * col for col in range(17)]
         for row in range(16)] for phase in range(16)
    ]

    def pretty(ticks):
        text = json.dumps([state, schedule, ticks], indent="\t")
        return text.replace("\n", "\r\n").encode("ascii")

    # The minus sign is the final byte of the first 64 KiB.
    start = b"[[" + _gap(65536 - 3) + b"-1000000],[[[1000000,-0]]],"
    end = b"1000000000000000]"
    boundary = start + _gap(131072 - len(start) - len(end)) + end
    return (
        ("tiny", tiny, [[0], [[[0, 0]]], 0]),
        ("mixed", mixed, two),
        ("indented", pretty(31), [state, schedule, 31]),
        ("boundary", boundary, [[-1000000], [[[1000000, 0]]], 10**15]),
        ("vertical", tiny.replace(b",", b",\v", 1), None),
        ("split", mixed.replace(b"-1000000", b"-\r\n\t1000000"), None),
        ("overshoot", pretty(2**256), None),
        ("excess", boundary + b" ", None),
    )
