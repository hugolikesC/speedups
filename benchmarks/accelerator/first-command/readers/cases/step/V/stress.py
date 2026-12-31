"""Boundary documents for the state, matrix and step-count reader."""

import json


def _compact(values):
    return json.dumps(values, separators=(",", ":")).encode("ascii")


def _coefficient(index):
    magnitude = 1000000 - index
    return -magnitude if index % 2 else magnitude


def cases():
    tiny = [[0], [[[0, 0]]], 0]
    signed = [[0, 1000000], [[[-1000000, 0, 999999], [1000000, 0, -999999]]], 0]
    signed_raw = (b" \r\n[\t[-0,1000000]\r,\n[[[-1000000,-0,999999],"
                  b" [1000000,0,-999999]]],\t-0]\n")

    # A one-field state still allows all sixteen schedule entries.
    steps = [[[_coefficient(i), -_coefficient(i)]] for i in range(16)]
    limits = [[-1000000], steps, 10**15]
    narrow = _compact(limits)

    # Count down to the largest legal entry in the final offset column.
    matrices = [[[_coefficient((15 - k) * 272 + (15 - r) * 17 + 16 - c)
                  for c in range(17)] for r in range(16)] for k in range(16)]
    full = [[-1000000, 1000000] * 8, matrices, 10**15 - 1]
    packed = _compact(full)
    first, comma, rest = packed.partition(b",")
    padded = first + comma + b" " * (131072 - len(packed)) + rest

    below = narrow.replace(b"-1000000", b"-1000001", 1)
    prefix, _, suffix = padded.rpartition(b"1000000")
    above = prefix + b"1000001" + suffix
    late = narrow.replace(b"1000000000000000]", b"1000000000000001]")
    # The low 64 bits are zero even though this negative count is invalid.
    wide = b"[[0],[[[0,0]]],-1" + b"0" * 8192 + b"]"

    return (
        ("tiny", b"[[0],[[[0,0]]],0]", tiny),
        ("signed", signed_raw, signed),
        ("limits", narrow, limits),
        ("full", padded, full),
        ("below", below, None),
        ("above", above, None),
        ("late", late, None),
        ("wide", wide, None),
    )
