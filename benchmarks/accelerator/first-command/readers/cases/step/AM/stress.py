"""Documents for a strict schedule reader, including the inclusive byte limit."""

import json

LIMIT = 128 * 1024


def _pack(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _pad(length):
    assert length >= 0
    return (b" \t\r\n" * ((length + 3) // 4))[:length]


def cases():
    tiny = [[1], [[[1, 0]]], 0]
    signed = [[0, 1000000, -1000000],
              [[[1, 0, 0, 7], [0, -1, 0, -1000000], [-1, 0, 0, 1000000]]], 0]
    signed_raw = (b"[[-0,1000000,-1000000],"
                  b"[[[1,0,-0,7],[0,-1,0,-1000000],[-1,0,0,1000000]]],-0]")

    near = [[-999999], [[[1, k]] for k in range(-8, 8)], 10**15 - 1]
    near_raw = _pack(near)
    near_raw += _pad(LIMIT - 1 - len(near_raw))

    state = [(-2)**i for i in range(16)]
    last = 16 * 16 * 17 - 1
    matrices = [
        [[2_000_000 * ((m * 16 + r) * 17 + c) // last - 1_000_000
          for c in range(17)] for r in range(16)]
        for m in range(16)
    ]
    # Place the first minus sign immediately before the 64 KiB boundary.
    front = b"[" + _pack(state) + b","
    front += _pad(LIMIT // 2 - 4 - len(front)) + _pack(matrices) + b","
    end = b"1000000000000000]"
    full = front + _pad(LIMIT - len(front) - len(end)) + end

    prefix = b"[[0],[[[1,0]]],"
    huge = b"1" + b"0" * 512 + b"]"
    overflow = prefix + _pad(LIMIT - len(prefix) - len(huge)) + huge

    return (
        ("tiny", b"[[1],[[[1,0]]],0]", tiny),
        ("signed", signed_raw, signed),
        ("near", near_raw, near),
        ("ceiling", full, [state, matrices, 10**15]),
        ("oversize", full + b" ", None),
        ("unclosed", full[:-1] + b" ", None),
        ("leading", b"[[0],[[[1,-00]]],0]", None),
        ("overflow", overflow, None),
    )
