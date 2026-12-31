"""Schedule input fixtures with failures after at least 255 complete rows."""

import json


def _compact(doc):
    return json.dumps(doc, separators=(",", ":")).encode("ascii")


def _large():
    state = [-1000000, 1000000, *range(-7, 7)]
    schedule = []
    for m in range(16):
        matrix = []
        for i in range(16):
            k = 16*m + i
            # Position-specific values expose missing or reordered rows.
            row = [(16*k + j + 1) * (-1 if j % 2 else 1) for j in range(16)]
            matrix.append(row + [k - 256])
        schedule.append(matrix)
    return [state, schedule, 10**15]


def _fill(doc):
    raw = _compact(doc)
    width, left = divmod(128 * 1024 - len(raw), raw.count(b","))
    whitespace = (b" \t\r\n" * (width // 4 + 1))[:width]
    return b" " * left + raw.replace(b",", b"," + whitespace)


def cases():
    tiny = [[0], [[[0, 0]]], 0]
    signed = [[0, -1000000], [[[1, 0, 1000000], [0, -1, -4]]], 0]
    varied = (b"\t[ [-0,\r\n -1000000], [ [ [1, -0,1000000],\n"
              b"[0,\t-1,-4] ] ] , -0 ] \r\n")

    packed_doc = _large()
    packed = _compact(packed_doc)
    limit_doc = _large()
    limit_doc[1][-1][-1][-1] = -1000000
    limit_doc[2] = 1
    limit = _fill(limit_doc)

    short = _large()
    short[1][-1][-1].pop()
    leading = packed.replace(b"-1]]],", b"-01]]],")
    overflow = packed.rpartition(b",")[0] + b",1" + b"0"*511 + b"]"
    return (
        ("tiny", b"[[0],[[[0,0]]],0]", tiny),
        ("signed", varied, signed),
        ("packed", packed, packed_doc),
        ("limit", limit, limit_doc),
        ("truncated", limit[:-1], None),
        ("leading", leading, None),
        ("short", _compact(short), None),
        ("overflow", overflow, None),
    )
