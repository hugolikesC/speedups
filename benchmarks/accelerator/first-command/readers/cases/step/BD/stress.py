"""Documents that separate long legal padding from malformed numbers."""

import json


def cases():
    tiny = b"[[0],[[[1,0]]],0]"
    mixed = (b"\r\n[ [-0, -1000000],\t[ [[1000000,-0,1], [1,0,-1000000]],"
             b"\n [[0,1,1],[1,-1,9]] ], -0 ] \t")
    mixed_answer = [[0, -1000000], [[[1000000, 0, 1], [1, 0, -1000000]],
                                     [[0, 1, 1], [1, -1, 9]]], 0]

    values = (-1000000, -999999, -1, 0, 1, 999999, 1000000)
    state = [values[i % 7] for i in range(16)]
    schedule = [[[values[(3 * k + 2 * j + i) % 7] for i in range(17)]
                 for j in range(16)] for k in range(16)]
    full = [state, schedule, 10**15 - 1]
    packed = json.dumps(full, separators=(",", ":")).encode("ascii")

    head = b"[[999999],[[[-1000000,1000000]]],"
    tail = b"1000000000000000]"
    padding = (128 << 10) - len(head) - len(tail)
    edge = head + (b" \r\n\t" * ((padding + 3) // 4))[:padding] + tail

    leading = b"[[-" + b"0" * 8193 + b"],[[[1,0]]],0]"
    wrapped = b"[[1],[[[1,-1" + b"0" * 65536 + b"7]]],1]"
    fraction = b"[[1],[[[0,1]]],0." + b"0" * 100000 + b"1]"
    return (
        ("tiny", tiny, [[0], [[[1, 0]]], 0]),
        ("mixed", mixed, mixed_answer),
        ("full", packed, full),
        ("edge", edge, [[999999], [[[-1000000, 1000000]]], 10**15]),
        ("leading", leading, None),
        ("wrapped", wrapped, None),
        ("fraction", fraction, None),
        ("truncated", edge[:-1], None),
    )
