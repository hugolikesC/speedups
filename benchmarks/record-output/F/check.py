"""Compare whole bytes with a fresh standard JSON dump after every edit."""

import json
import sys
from copy import deepcopy
from itertools import product
from random import Random
from unittest.mock import patch

if __package__:
    from . import candidate
else:
    import candidate


def reference(table, values):
    rows = [[key, values[table[key]]] for key in sorted(table)]
    return (json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
            + "\n").encode("ascii")


def exercise():
    encoder = candidate.make()
    table, values, saved = {}, {}, []
    modulus = sys.hash_info.modulus
    deep = "leaf"
    for i in range(32):
        deep = [deep] if i % 2 else {"branch": deep}
    source = {
        0: None, 1: False, 2: 0, 3: True, 4: 1,
        5: {"b": 1, "a": 2}, 6: {"a": 2, "b": 1},
        7: ["\r\n\t\x00\"\\\x7f", -10**18, 10**18, "🎒", "\ud800", "\udfff"],
        8: deep, 9: {}, 10: [], 11: "é", 12: "e\u0301", 13: "null",
        modulus: {"\udc00": "low", "": None}, 2 * modulus: ["collision"],
    }
    for i in range(14, 400):
        source[i] = {"n": i, "metadata": [None, bool(i % 2), [str(i), "δ"]]}

    def send(snapshot):
        # Mutate and reuse both input dictionaries. Recreate payload objects.
        table.clear()
        table.update(snapshot)
        values.clear()
        values.update((v, deepcopy(source[v])) for v in table.values())
        values[399] = deepcopy(source[399])  # Irrelevant values are permitted.
        expected = reference(table, values)
        before = tuple(table.items()), json.dumps(values)
        actual = encoder.encode(table, values)
        assert type(actual) is bytes and actual == expected, (len(saved), actual, expected)
        assert before == (tuple(table.items()), json.dumps(values))
        assert encoder.names == sorted(table)
        assert encoder.ids == tuple(table[k] for k in sorted(table))
        saved.append((actual, expected))

    send({})
    send({"": 0})
    send({"": 0, "x": 0})
    send({"x": 0, "": 0})
    send({"x": 1, "": 5})
    send({"x": 2, "": 6})  # Python equality would hide both changes.
    # The first and last names escape identically but sort on opposite
    # sides of the middle one. Retain both rows.
    tricky = {"\ud800\udc00": 7, "\ue000": 8, "\U00010000": 9, "\udfff": 10,
              "": modulus, "\n\t\"\\": 2 * modulus, "\x00": 0, "é": 11, "e\u0301": 12}
    send(tricky)
    send(dict(reversed(list(tricky.items()))))
    send({**tricky, "": 2 * modulus, "\n\t\"\\": modulus})
    send({"new": 3})
    send({"new": 4})
    send({})
    send(tricky)

    keys = [f"section/{i:02}" for i in range(47)]
    send(dict(zip(keys, range(47))))
    send(dict(zip(keys, range(100, 147))))
    send(dict(zip(keys, range(200, 247))))
    send(dict(zip(keys, range(200, 247))))
    send(dict(zip(keys, [201] * 47)))
    send({k: i % 5 for i, k in enumerate(keys)})
    send({k: (i + 1) % 5 for i, k in enumerate(keys)})

    rng = Random(2901)
    names = keys + list(tricky) + ["🧩", "\ud800", "A", "a", "],["]
    live = {}
    for i in range(160):
        if i % 10 == 0:
            live = {k: rng.randrange(390) for k in rng.sample(names, rng.randrange(1, 55))}
        else:
            for _ in range(rng.randrange(1, 9)):
                name = rng.choice(names)
                if rng.randrange(4):
                    live[name] = rng.randrange(12 if i % 3 else 390)
                else:
                    live.pop(name, None)
        items = list(live.items())
        rng.shuffle(items)
        send(dict(items))
    send({})
    assert all(actual == wanted for actual, wanted in saved)
    return len(saved)


def recycled():
    # Reuse the very same nested object under successive version IDs.
    writer = candidate.make()
    table, values, payload = {}, {}, {"list": []}
    for version, value in ((0, True), (1, 1), (2, False), (3, 0), (0, True)):
        values.clear()
        payload["list"][:] = [value]
        table["x"] = version
        values[version] = payload
        assert writer.encode(table, values) == reference(table, values)
    independent = candidate.make()
    assert independent.encode({"x": 0}, {0: None}) == b'[["x",null]]\n'
    assert writer.encode(table, values) == reference(table, values)


def transitions():
    # Test every pair of small snapshots. Two of these keys quote identically.
    keys = ("\ud800\udc00", "\ue000", "\U00010000")
    values = {0: False, 1: 0, 2: {"z": [], "a": None}}
    cases = []
    for choices in product((None, 0, 1, 2), repeat=3):
        table = {key: x for key, x in zip(keys, choices) if x is not None}
        cases.append((table, reference(table, values)))
    writer = candidate.make()
    for left, right in product(cases, repeat=2):
        for table, expected in (left, right):
            assert writer.encode(table, values) == expected
    return len(cases) ** 2


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    recycled()
    pairs = transitions()
    count = exercise()
    with patch.object(candidate, "_writer", None):
        assert exercise() == count
    print(f"PASS {pairs} transitions plus {count} snapshots per writer")
