"""Synthetic dock manifests for checking a two-table reader."""

import json


def _arrival(i):
    day, slot = divmod(i, 2048)
    minute = day * 1440 + 360 + slot // 3
    item = 1000 + (slot * 17 + day * 11) % 128
    cartons = 1 + (slot * 7 + slot // 13) % 48
    grams = cartons * (4000 + 250 * (item % 33))
    return [minute, item, cartons, grams]


def _encode(manifest):
    return json.dumps(manifest, separators=(",", ":")).encode("ascii")


def cases():
    idle = {"red": [], "blue": []}
    transfer = {"blue": [[0, 8307, -40, -1000000]], "red": [[0, 8307, 40, 1000000]]}
    midnight = (b' \t{ "\\u0062l\\u0075e" : [[-0, 8307, -40, -1000000]],\r\n'
                b'  "r\\u0065d" : [[-0, 8307, 40, 1000000]] }\n')

    inbound = [_arrival(i) for i in range(64)]
    t, item, qty, weight = inbound[-1]
    inbound.append([t + 1, item, -qty, -weight])
    inbound.append([t + 2, item, qty + 1, weight + weight // qty])
    recount = {"red": inbound, "blue": []}
    spaced = json.dumps(recount, indent=2).encode("ascii")

    arrivals = [_arrival(i) for i in range(16384)]
    departures = [[t + 45, sku, -q, -g] for t, sku, q, g in arrivals]
    dock = {"red": arrivals, "blue": departures}
    spill = {"red": arrivals + [_arrival(16384)], "blue": []}

    return (
        ("idle", _encode(idle), idle),
        ("midnight", midnight, transfer),
        ("recount", spaced, recount),
        ("crossdock", _encode(dock), dock),
        ("truncated", spaced[:-3], None),
        ("padded", b'{"red":[[360,0042,6,72000]],"blue":[]}', None),
        ("overweight", b'{"red":[[720,3977,101,1000001]],"blue":[]}', None),
        ("spill", _encode(spill), None),
    )
