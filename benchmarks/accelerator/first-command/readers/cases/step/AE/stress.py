"""Input fixtures for narrow matrices with mostly zero entries."""

import json


def cases():
    tiny = b"[[0],[[[0,0]]],0]"
    offsets = (1000000,) + (0,) * 14 + (-1000000,)
    frames = [b"[[ -0,\t" + str(value).encode("ascii") + b"\r]]" for value in offsets]
    signed = b" \t[\r[-0], [\n" + b",\n".join(frames) + b"\t], -0 ]\n"
    signed_values = [[0], [[[0, value]] for value in offsets], 0]

    # Put the last short matrix after a long run of legal whitespace.
    pair = b"[[0,-0,0],[-0,0,-0]]"
    prefix = b"[[-0,0],[" + (pair + b",") * 15
    suffix = b"],1]"
    room = 128 * 1024 - len(prefix) - len(pair) - len(suffix)
    space = b" \t\r\n" * (room // 4) + b" " * (room % 4)
    full = prefix + space + pair + suffix
    full_values = [[0, 0], [[[0, 0, 0], [0, 0, 0]] for _ in range(16)], 1]

    # Move a single signed entry through the columns, including the offset.
    schedule = []
    for phase in range(16):
        matrix = []
        for i in range(16):
            row = [0] * 17
            row[(phase + 2 * i) % 17] = 1 if i % 2 else -1
            matrix.append(row)
        schedule.append(matrix)
    wide_values = [[-1000000] + [0] * 14 + [1000000], schedule, 10**15]
    wide = json.dumps(wide_values, separators=(",", ":")).encode("ascii")

    return (
        ("tiny", tiny, [[0], [[[0, 0]]], 0]),
        ("signed", signed, signed_values),
        ("ceiling", full, full_values),
        ("sparse", wide, wide_values),
        ("shortrow", prefix + b"[[0,-0,0],[-0,0]]" + suffix, None),
        ("padded", b"[[0],[[[0,-00]]],0]", None),
        ("unfinished", b"[[0],[[[0,-0]]],-0", None),
        ("overflow", b"[[0],[[[0,0]]],1" + b"0" * 8192 + b"]", None),
    )
