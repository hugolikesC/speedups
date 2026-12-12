"""Differential and state-retention checks for candidate.py."""

import json
import random
import sys
from copy import deepcopy

from candidate import make


def reference(table, values):
    rows = [[k, values[table[k]]] for k in sorted(table)]
    return (json.dumps(rows, ensure_ascii=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("ascii")


def check(encoder, table, values):
    names = tuple(table.items())
    ids = tuple(values)
    payloads = json.dumps(list(values.values()))
    expected = reference(table, values)
    actual = encoder.encode(table, values)
    assert type(actual) is bytes and actual == expected
    assert names == tuple(table.items()) and ids == tuple(values)
    assert payloads == json.dumps(list(values.values()))
    assert encoder._before == table and encoder._before is not table
    assert encoder._order == sorted(table)
    assert actual == encoder._result
    if encoder._rows is not None:
        assert list(encoder._rows) == sorted(table)
        for k, fragment in encoder._rows.items():
            row = json.dumps([k, values[table[k]]], separators=(",", ":"))
            assert fragment == row[2:-1].encode("ascii")
    return actual, expected


def adversarial():
    encoder = make()
    table, values = {}, {}
    saved = [check(encoder, table, values)]
    # Distinct names with identical JSON escapes, raw vs escaped ordering,
    # hash collisions, and an ID too large for ordinary decimal conversion.
    names = ["\ud800\udc00", "\ue000", "\U00010000", "", "\0", "\x7f", "\n",
             "\\n", '"', "\\", "a,b", "a.b", "[]", "e\u0301", "\xe9",
             "\ud800", "\udfff", '],["', " ", "0", "\t", "\U0010ffff"]
    deep = None
    for _ in range(16):
        deep = [{"#": deep}]
    items = [True, 1, False, 0, None, "", -10**18, 10**18, deep,
             {"x": 1, "y": 2}, {"y": 2, "x": 1}, "\ud800\n\udfff",
             {"": "\\n", "\udc00": ["\x00", "\U0001f332"]}]
    items.extend(names[len(items):])
    keys = [i * sys.hash_info.modulus for i in range(len(names) - 1)] + [1 << 20000]
    catalog = dict(zip(keys, items))
    special = 3
    catalog[special] = [[1], ["two"], ["three", 4], '],["",0.5],["', "end],["]
    original = dict(zip(names, keys))

    def emit(snapshot):
        table.clear()
        table.update(snapshot)
        values.clear()
        values.update({v: deepcopy(catalog[v]) for v in table.values()})
        values[7] = ["unused"]
        saved.append(check(encoder, table, values))

    emit(original)
    emit(dict(reversed(list(original.items()))))
    edited = {**original, "": keys[0], "0": special, "\x7f": keys[10]}
    emit(edited)
    assert encoder._rows is not None and encoder._marked
    emit({**edited, "a.b": keys[0], "\n": keys[9]})
    moved = dict(edited)
    moved["!"] = moved.pop("a.b")
    moved["\uffff"] = moved.pop("\n")
    emit(moved)
    emit({**moved, "copy": keys[0]})
    emit(original)
    emit({})
    emit(edited)  # Ambiguous cold dump, then drop the offending ID.
    emit(original)
    assert encoder._rows is not None and encoder._marked
    emit({k: special for k in names})
    emit({"x": 0})
    emit({})
    emit(original)
    assert all(a == b for a, b in saved)

    # Reuse one payload object under a different ID after retiring the first.
    encoder = make()
    data = {"p": [0]}
    snapshot = {str(i): 0 for i in range(40)}
    one = check(encoder, snapshot, {0: data})
    data["p"][0] = 9
    snapshot.update(dict.fromkeys(snapshot, 1))
    check(encoder, snapshot, {1: data})
    check(make(), snapshot, {1: False})
    check(encoder, snapshot, {1: {"p": [9]}})
    assert one[0] == one[1]


def transitions():
    # Probe results must never justify a hit. Test changes away from probes,
    # changes in the key set, false boundaries and sudden complete replacement.
    encoder = make()
    table = {f"row-{i:03d}": i for i in range(60)}
    values = {i: {"a": i, "s": "long" * 32} for i in range(120)}
    first = check(encoder, table, values)
    assert encoder._rows is None
    for count in (3, 12, 20):
        for i in range(count):
            table[f"row-{i:03d}"] += 1
        check(encoder, table, values)
        assert encoder._rows is not None and not encoder._marked
    table["end],["] = table.pop("row-002")
    check(encoder, table, values)
    del table["row-022"]
    check(encoder, table, values)
    table["new"] = table["row-005"]
    check(encoder, table, values)
    table.update(dict.fromkeys(table, 119))
    check(encoder, table, values)
    assert encoder._rows is None
    # The quote closing this name creates a spurious delimiter in the dump.
    del table["end],["]
    check(encoder, table, values)
    assert encoder._rows is not None and encoder._marked
    check(encoder, {}, {})
    assert first[0] == first[1]


def mixed(seed):
    rng = random.Random(seed)
    encoder = make()
    catalog = {}
    for i in range(180):
        catalog[i] = (i, None, "x" * (i + 1), {"a": [i, True, "a\tb"]},
                      [[], ["", i]], {"n": {"\udfff": i}})[i % 6]
    names = [f"item-{i}" for i in range(150)]
    table = {}
    for step in range(180):
        mode = step % 15
        if mode in (0, 7):
            n = rng.choice((1, 7, 8, 15, 27, 40, 80, 140))
            table = {k: rng.randrange(180) for k in rng.sample(names, n)}
        elif mode == 1:
            table = dict.fromkeys(table, rng.randrange(180))
        elif mode == 2:
            table = dict(reversed(list(table.items())))
        elif mode == 3:
            table = {k: rng.randrange(180) for k in table}
        elif mode == 4:
            for k in rng.sample(list(table), len(table) // 2):
                del table[k]
        elif mode == 5:
            table.clear()
        elif mode == 6:
            table = dict.fromkeys(names, 1)
        else:
            for _ in range(rng.randrange(1, 6)):
                if table and rng.randrange(4) == 0:
                    del table[rng.choice(list(table))]
                key = rng.choice(list(table) if table and rng.randrange(3) else names)
                table[key] = rng.randrange(180)
        values = {v: deepcopy(catalog[v]) for v in table.values()}
        check(encoder, table, values)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    adversarial()
    transitions()
    for seed in (1, 2):
        mixed(seed)
    print("Exact bytes, input integrity and current-only state passed.")
