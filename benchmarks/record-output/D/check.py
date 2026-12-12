"""Compare each result with a fresh public JSON dump, including exact framing."""

import json
from copy import deepcopy
from random import Random

if __package__:
    from .candidate import make
else:
    from candidate import make


def dump(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def verify(encoder, table, values, history):
    before = list(table.items()), [(v, dump(x)) for v, x in values.items()]
    names = sorted(table)
    rows = [[k, values[table[k]]] for k in names]
    expected = (dump(rows) + "\n").encode("ascii")
    result = encoder.encode(table, values)
    if type(result) is not bytes or result != expected:
        raise AssertionError(f"output mismatch at snapshot {len(history)}")
    if before != (list(table.items()), [(v, dump(x)) for v, x in values.items()]):
        raise AssertionError("the encoder changed its inputs")
    if encoder.names != names or encoder.ids != tuple(map(table.get, names)):
        raise AssertionError("stale keys or versions")
    if encoder.quoted is not None and encoder.quoted != [len(dump(k)) for k in names]:
        raise AssertionError("stale quoted-name lengths")
    if encoder.starts is not None:
        bounds = encoder.starts
        if len(bounds) != len(names) + 1 or bounds[0] != 1 or bounds[-1] != len(result) - 1:
            raise AssertionError("stale row index")
        for i, (row, start, stop) in enumerate(zip(rows, bounds, bounds[1:])):
            if result[start:stop - 1] != dump(row).encode("ascii"):
                raise AssertionError("wrong byte span")
            if encoder.widths[i] != stop - start:
                raise AssertionError("wrong row width")
    elif encoder.widths is not None:
        raise AssertionError("stale width list")
    history.append((result, expected))


def replay(snapshots, bank):
    # Refill the same mutable dictionaries after each answer.
    encoder, table, values = make(), {}, {}
    history = []
    for stock in snapshots:
        table.clear()
        table.update(stock)
        values.clear()
        values.update((v, deepcopy(bank[v])) for v in table.values())
        values[9999] = ["unreferenced"]
        verify(encoder, table, values, history)
    if any(got != expected for got, expected in history):
        raise AssertionError("an old result changed")


def edge_cases():
    a, b, c = "\ud83d\ude00", "\ue000", "\U0001f600"
    # a and c have the same JSON spelling but compare differently as names.
    huge = 10**5000
    nested = "bottom"
    for _ in range(32):
        nested = [nested]
    bank = {0: None, 1: {"first": True, "second": 0}, 2: {"second": False, "first": 1},
            3: "\n\ud800\0\\\"", 4: [[0], ["marker"]], 5: nested, 6: [],
            7: 10**18, 8: -10**18, 9: None, 10: "ends],[",
            2**61 - 1: {}, huge: [True, False, None]}
    base = {str(i): i % 4 for i in range(40)}
    base.update({a: 1, b: 3, c: 2, "": 5, 'a,"\n': 6, "x\0y": 7, "\udfff": 8})
    swapped = {**base, a: 2, c: 1}
    middle = {k: v for k, v in swapped.items() if k not in (a, "12", "13")}
    middle.update({"12a": huge, "12b": 2**61 - 1, "14": 5})
    nested_marker = {**base, "2": 4}
    name_marker = {**base, "tail],[": 10}
    edges = {k: v for k, v in base.items() if k not in ("", c)}
    edges["\U0010ffff"] = 0
    replay([{}, {"one": 0}, base, dict(reversed(list(base.items()))), swapped,
            middle, {**middle, a: 1}, base, edges, base, {**base, "0": 9},
            {**base, "1": 4, "2": 4}, {}, nested_marker, {**nested_marker, "1": 3},
            {k: 4 for k in base}, {**base, "": 4}, {}, name_marker,
            {**name_marker, "added": 7}, base, {}, {}, base], bank)


def moves():
    keys = [f"slot-{i}-" + "\\\"\ud800" * (i % 5) for i in range(30)]
    bank = {i: {"value": "v" * (99 + i), "more": [i, -i]} for i in range(32)}
    base = dict(zip(keys, range(30)))
    rotated = dict(zip(keys, [29] + list(range(29))))
    mixed = {**rotated, keys[6]: 30, keys[19]: 31}
    replay([base, rotated, base, mixed, {k: 0 for k in keys}, base], bank)


def walk(seed):
    rng = Random(seed)
    bank = {i: {"id": i, "note": "x" * (i % 31), "active": i % 2 == 0}
            for i in range(115)}
    keys = [f"row-{i:03}" for i in range(130)]
    table = {k: rng.randrange(90) for k in keys[:95]}
    snapshots = []
    for i in range(100):
        if i % 17 == 0:
            table = {k: rng.randrange(115) for k in rng.sample(keys, 95)}
        for key in rng.sample(keys, rng.randrange(9)):
            if rng.randrange(4):
                table[key] = rng.randrange(115)
            else:
                table.pop(key, None)
        pairs = list(table.items())
        rng.shuffle(pairs)
        snapshots.append(dict(pairs))
    replay(snapshots, bank)


def main():
    edge_cases()
    moves()
    walk(1)
    walk(2)
    left, right = make(), make()
    payload = [1]
    history = []
    verify(left, {"a": 1}, {1: payload}, history)
    payload[0] = 2
    verify(right, {"a": 1}, {1: payload}, history)
    verify(left, {"a": 1}, {1: [1]}, history)
    verify(left, {"a": 2}, {2: payload}, history)
    print("Snapshot, Unicode, alias, edit and retention checks passed.")


if __name__ == "__main__":
    main()
