"""Check full bytes against a direct dump, including every small transition."""

import json
from copy import deepcopy
from itertools import product
from random import Random
from sys import hash_info

from candidate import make


def reference(table, values):
    data = [[k, values[table[k]]] for k in sorted(table)]
    text = json.dumps(data, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")


def inputs(table, values):
    # Keep the IDs as ints. Very large IDs need never be converted to decimal.
    return tuple(table.items()), tuple(values), json.dumps(list(values.values()))


def verify(encoder, table, values):
    before = inputs(table, values)
    expected = reference(table, values)
    actual = encoder.encode(table, values)
    assert type(actual) is bytes and actual == expected, (actual, expected)
    assert inputs(table, values) == before, "modified an input"
    # These checks also cover eviction and the ordering invariant of this cache.
    assert encoder._versions == table and encoder._versions is not table
    assert list(encoder._rows) == sorted(table)
    return actual


def special_cases():
    encoder = make()
    assert verify(encoder, {}, {}) == b"[]\n"

    # Two distinct names produce the same JSON escapes, with a third in between.
    table = {"\U0001f600": 2, "\ue000": 1, "\ud83d\ude00": 0}
    values = {0: "pair", 1: "mid", 2: "scalar"}
    first = verify(encoder, table, values)
    assert first == (
        b'[["\\ud83d\\ude00","pair"],["\\ue000","mid"],'
        b'["\\ud83d\\ude00","scalar"]]\n'
    )
    shuffled = dict(reversed(table.items()))
    assert verify(encoder, shuffled, values.copy()) is first
    other = make()
    assert verify(other, table, {0: None, 1: False, 2: [0]}) != first
    row = encoder._rows["\ue000"]
    table["\U0001f600"] = 0
    verify(encoder, table, values)
    assert encoder._rows["\ue000"] is row
    table[""] = table.pop("\ud83d\ude00")
    verify(encoder, table, values)
    assert encoder._rows["\ue000"] is row

    # Change a payload object in place between calls, giving it a new ID.
    table.clear()
    table["x"] = 3
    payload = {"items": [1]}
    values = {3: payload}
    saved = verify(encoder, table, values)
    values.clear()
    payload["items"].append(2)
    table["x"] = 4
    values[4] = payload
    assert verify(encoder, table, values) != saved
    table.clear()
    assert verify(encoder, table, values) == b"[]\n"
    table["x"] = 3
    assert verify(encoder, table, {3: {"items": [1]}}) == saved
    assert saved == b'[["x",{"items":[1]}]]\n'

    # All three payloads compare equal in Python, but give three different rows.
    variants = [{"a": 1, "b": None}, {"b": None, "a": 1}, {"b": None, "a": True}]
    outputs = set()
    for version, variant in enumerate(variants, start=5):
        table["x"] = version
        outputs.add(verify(encoder, table, {version: variant}))
    assert len(outputs) == 3


def exhaustive():
    # Distinct IDs can hash equally. Equal Python payloads can serialize differently.
    values = {0: False, hash_info.modulus: 0, 7: None}
    names = ("", "\ud800", "z")
    tables = [
        {k: v for k, v in zip(names, ids) if v is not None}
        for ids in product((None, *values), repeat=len(names))
    ]
    for start in tables:
        encoder = make()
        for end in tables:
            verify(encoder, start, values)
            verify(encoder, end, values)
    return len(tables) ** 2


def changing_stream():
    rng = Random(314159)
    names = ["", "a", "\x00", "é", "e\u0301", "\\\"\n\t", "\udc00", "\ud800"]
    names += [f"key #{i}" for i in range(25)]
    nested = "leaf"
    for _ in range(16):
        nested = [{"x": nested}]
    catalog = {
        0: {"b": True, "a": None}, 1: {"a": None, "b": True},
        2: 1, 3: True, 4: False, 5: 0, 6: [], 7: {},
        8: [-(10**18), 10**18, "\n\r\"\\\x00\udfff", "\U0001f600"],
        1 << 20000: nested,
    }
    ids = list(catalog)
    encoder = make()
    table, values, saved = {}, {}, []
    state = dict(zip(names, ids))
    for step in range(512):
        if step % 11:
            for _ in range(1 + step % 7):
                key = rng.choice(names)
                if rng.randrange(4) == 0:
                    state.pop(key, None)
                else:
                    state[key] = rng.choice(ids)
        # Reuse both caller dictionaries but recreate the payloads and shuffle.
        items = list(state.items())
        rng.shuffle(items)
        table.clear()
        table.update(items)
        values.clear()
        values.update((v, deepcopy(catalog[v])) for v in dict.fromkeys(table.values()))
        saved.append((verify(encoder, table, values), reference(table, values)))
    assert all(actual == expected for actual, expected in saved)
    return len(saved)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run check.py with assertions enabled")
    special_cases()
    pairs = exhaustive()
    count = changing_stream()
    print(f"OK - targeted cases, {pairs} ordered pairs, {count} stream snapshots")
