"""Deterministic snapshot checks against the standard JSON encoder."""

from copy import deepcopy
import json
from random import Random

from candidate import make


def _freeze(x):
    """Observe container identity, order, scalar types and values."""
    if type(x) is dict:
        return id(x), tuple((_freeze(k), _freeze(v)) for k, v in x.items())
    if type(x) is list:
        return id(x), tuple(map(_freeze, x))
    return type(x), x


def verify(make):
    """Check independent streams and return the number of snapshots."""
    saved = []

    def check(encoder, table, values):
        before = _freeze(table), _freeze(values)
        rows = [[k, values[v]] for k, v in sorted(table.items())]
        text = json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
        want = text.encode("ascii") + b"\n"
        got = encoder.encode(table, values)
        if type(got) is not bytes or got != want:
            raise AssertionError(f"incorrect JSON in snapshot {len(saved) + 1}")
        if (_freeze(table), _freeze(values)) != before:
            raise AssertionError("input mutation")
        saved.append((got, want))

    a, b = make(), make()
    names = ["", ",", "0.0", '"",0.0,', '","', "],[]", "\\u0000", "\0", "\n",
             "é", "e\u0301", "\ud800", "\udfff", "\ud83d\ude00", "\ue000",
             "\U0001f600", "\U0010ffff"]
    trap = {"": ["", "0.0", '"",0.0,', [",", "", None], {"\ud800": names[:]}],
            '","': {"z": [True, 1, False, 0], "a": {"\udc00": "é"}}}
    deep = "0.0"
    for i in range(32):
        deep = [deep] if i % 2 else {"": deep}
    conflict = (1 << 61) - 1
    catalog = dict(enumerate([trap, False, 0, True, 1, None, "", [], {},
                              {"b": 1, "a": 2}, {"a": 2, "b": 1},
                              -10**18, 10**18, deep]))
    catalog[conflict] = '""'  # Shares an integer hash with zero on 64-bit CPython.
    catalog[1 << 120] = ["", "0.0", '"",0.0,']
    ids = list(catalog)
    table, values = {}, {}

    def emit():
        values.clear()
        for v in sorted(set(table.values()), reverse=True):
            values[v] = deepcopy(catalog[v])
        check(a, table, values)

    emit()
    for v in ids:
        table[""] = v
        emit()
    table.update((k, 0) for k in names)
    emit()
    check(b, table.copy(), {0: {"other": None}})
    for shift in (0, 1, 7, 0):
        table.update((k, ids[(i + shift) % len(ids)]) for i, k in enumerate(names))
        emit()
    # These two distinct Python names have identical escaped JSON spelling.
    x, y = "\ud83d\ude00", "\U0001f600"
    table[x], table[y] = table[y], table[x]
    emit()
    table["renamed"] = table.pop("")
    emit()
    table.clear()
    emit()
    check(b, {"": 0, "renamed": 0}, {0: {"other": None}, 1: "unused"})

    catalog.update((100 + i, {"i": i, "nested": [",", i % 2]}) for i in range(64))
    keys = [f"entry-{i:04}" for i in range(1025)]
    for n in (31, 32, 33, 255, 256, 257, 1024, 1025):
        table.update((keys[i], 100 + i % 64) for i in reversed(range(n)))
        emit()
    for i in (0, 512, 1024):
        table[keys[i]] = 0
        emit()
    table = dict(reversed(list(table.items())))
    emit()
    for i in (512, 0, 1024):
        table["new," + keys[i]] = table.pop(keys[i])
        emit()
    table.clear()
    emit()
    table.update((k, 0) for k in reversed(names))
    emit()

    # Exercise both the scalar and nested bulk encodings with frame-like text.
    fragments = ["\0", ",\0],[", ',"",0.0,', '\\"', '],0.0,["', "\n",
                 "0.0", "", "null", "\udbff", "é", "𝄞", "\ud834\udd1e"]
    literals = [left + right for left in fragments for right in fragments]
    scalar = {i: s for i, s in enumerate(literals)}
    nested = {i: [s, {"": ["", s, 0, None, False]}, ["0.0"]]
              for i, s in enumerate(literals)}
    pair_names = {f"{s}-{i}": i for i, s in enumerate(literals)}
    for data in (scalar, nested):
        enc = make()
        check(enc, pair_names, data)
        check(enc, dict(reversed(list(pair_names.items()))), data)
        check(enc, {"renamed": 7}, data)
        check(enc, pair_names, data)

    # Hold a large shared value fixed through a burst, then replace everything
    # and permute the new IDs. Probe the transition back to cached fragments.
    enc = make()
    burst = {i: i for i in range(80)}
    burst[0] = {"summary": "\u2603" * 1024}
    for versions in (range(20), [0, *range(21, 40)], range(40, 60),
                     range(40, 60), reversed(range(40, 60)), range(41, 61)):
        check(enc, dict(zip(keys, versions)), burst)

    # Reuse a single mutable table. Mix high turnover and tiny edits, including
    # repeated IDs that disappear and later return with freshly copied values.
    rng = Random(731)
    a = make()
    table = {}
    catalog = dict(nested)
    catalog.update({i + 1000: s for i, s in scalar.items()})
    pool = list(catalog)
    for step in range(66):
        if step % 11 == 0:
            table.clear()
        if step % 11 in (1, 2, 3):
            table.update(zip(keys[:57], rng.sample(pool, 57)))
        elif step % 11 == 4:
            table.update((k, 5) for k in keys[:57])
        else:
            for _ in range(rng.randrange(6)):
                k = rng.choice(keys[:70])
                if rng.randrange(4):
                    table[k] = rng.choice(pool)
                else:
                    table.pop(k, None)
        emit()
    if any(got != want for got, want in saved):
        raise AssertionError("a later call changed an earlier result")
    return len(saved)


if __name__ == "__main__":
    print("OK.", verify(make), "snapshots matched the direct JSON encoding.")
