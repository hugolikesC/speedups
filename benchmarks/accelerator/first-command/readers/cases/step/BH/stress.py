"""Synthetic loading dock and distribution center input documents."""

import json


def _depots():
    transfers = []
    for origin in range(4):
        matrix = [[int(i == j) for j in range(4)] + [0] for i in range(4)]
        matrix[origin][-1] = -1000000
        matrix[(origin + 1) % 4][-1] = 1000000
        transfers.append(matrix)
    return [[1000000, -1000000, 45000, -45000], transfers, 10**15]


def _sorter():
    # Fifteen conveyor zones and one cumulative dispatch counter.
    state = [3 + (7 * i) % 19 for i in range(15)] + [423]
    waves = []
    for feed in (12, 16, 20, 22, 22, 15, 8, 0, 10, 21, 24, 19, 14, 6, 0, 0):
        matrix = [[0] * 17 for _ in range(16)]
        matrix[0][-1] = feed
        for i in range(1, 16):
            matrix[i][i - 1] = 1
        matrix[-1][-2] = 1
        waves.append(matrix)
    return [state, waves, 64]


def _compact(document):
    return json.dumps(document, separators=(",", ":")).encode("ascii")


def cases():
    pallet = [[8], [[[1, -2]]], 4]
    dock = [[36, 0, 5], [[[1, 0, 0, -6], [0, 0, 0, 6], [0, 1, 1, 0]],
                         [[1, 0, 0, -3], [0, 0, 0, 3], [0, 1, 1, 0]]], 0]
    spaced = (b" \t[ [36, -0, 5],\r\n[ [[1,0,0,-6], [0,0,0,6], [0,1,1,-0]],"
              b"\n\t[[1,0,0,-3], [0,0,0,3], [0,1,1,0]] ], -0 ]\r\n")
    depots = _depots()
    sorter = _sorter()
    export = json.dumps(sorter, indent=2).encode("ascii")
    block = export.ljust(128 * 1024 - 2, b" ") + b"\r\n"
    excess = _depots()
    excess[1][-1][-1][-1] = -1000001
    return (
        ("pallet", _compact(pallet), pallet),
        ("crossdock", spaced, dock),
        ("depots", _compact(depots), depots),
        ("sorter", block, sorter),
        ("oversize", block + b"\n", None),
        ("overweight", _compact(excess), None),
        ("padded", b"[[8],[[[1,-2]]],04]", None),
        ("truncated", export[:-1], None),
    )
