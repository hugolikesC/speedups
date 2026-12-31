"""Reader cases with repeated rows and near-identical matrices."""

import json


def _calendar(ticks):
    state = [(-1)**j * (1_000_000 - j // 2) for j in range(16)]
    schedule = []
    for phase in range(16):
        rows = [state + [999900 + i] for i in range(15)]
        rows.append(state + [999980 + phase])
        schedule.append(rows)
    return [state, schedule, ticks]


def _encode(data):
    return json.dumps(data, separators=(",", ":")).encode("ascii")


def cases():
    tiny = [[0], [[[0, 0]]], 0]
    echoes = [[0], [[[0, 0]] for _ in range(15)] + [[[0, -1]]], 0]
    signed = (b" \t[[-0],\r\n[" + b"[[-0,-0]],\n" * 15
              + b"[[-0,-1]]], -0]\r")
    full = _calendar(10**15)
    compact = _encode(full)
    wide = _calendar(10**15 - 1)
    spaced = _encode(wide).replace(b",", b"," + b" \t\r\n" * 5)
    padded = b" " * (128 * 1024 - len(spaced)) + spaced

    ragged = _calendar(10**15)
    ragged[1][-1][-1].pop()
    return (
        ("tiny", _encode(tiny), tiny),
        ("echoes", signed, echoes),
        ("columns", compact, full),
        ("padded", padded, wide),
        ("truncated", padded[:-1], None),
        ("leading", signed.replace(b"-1", b"-01"), None),
        ("overflow", compact[:-1] + b"0" * 240 + b"]", None),
        ("ragged", _encode(ragged), None),
    )
