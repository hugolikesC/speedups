"""Check exact snapshot bytes on generated data. Run python3 -B check.py."""

import json
import sys
from copy import deepcopy
from random import Random

from candidate import make


def _reference(table, values):
    rows = [[k, values[table[k]]] for k in sorted(table)]
    return (json.dumps(rows, ensure_ascii=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("ascii")


def _generated(seed, verify):
    rng = Random(seed)
    encoder = make()
    names = [f"rack/{i:03d}" for i in range(96)]
    pool = {
        i: {"version": i, "data": [None, i % 2 == 0, -i, f'part "{i}"\nΩ']}
        for i in range(40)
    }
    table, values = {}, {}
    for step in range(48):
        if step % 16 == 0:
            table.clear()
        elif step % 8 == 1:
            table.update((k, rng.randrange(40)) for k in rng.sample(names, 80))
        elif step % 8 == 2:
            # Rebuild the same mappings in a different insertion order.
            pairs = list(table.items())
            rng.shuffle(pairs)
            table.clear()
            table.update(pairs)
        elif step % 8 != 3:
            for k in rng.sample(names, 1 if step % 2 else 24):
                if rng.randrange(4):
                    table[k] = rng.randrange(40)
                else:
                    table.pop(k, None)
        ids = sorted(set(table.values()) | {step % 40})
        rng.shuffle(ids)
        values.clear()
        values.update((i, deepcopy(pool[i])) for i in ids)
        verify(encoder, table, values)


def _boundaries(verify):
    encoder = make()
    # Equal-size renames preserve the ID tuple while changing the first row.
    values = {1: 'v', 2: {"x": []}}
    for names in (("b", "c"), ("a", "b"), ("a", "c"), ("c", "d")):
        verify(encoder, dict(zip(names, values, strict=True)), values)

    # Distinct colliding IDs, two full batches and a one-element tail.
    # Include delimiter lookalikes nested in both strings and containers.
    tricky = [',"",0.0,', ',0.0,', '\\"', '",', "", 0, None, ["", "0.0"]]
    ids = [i * sys.hash_info.modulus for i in range(129)]
    values = {
        key: {"": [i, tricky, {"0.0": ',"",0.0,'}]} if i % 2 else [tricky, i]
        for i, key in enumerate(ids)
    }
    names = [f"n{i:03}" for i in range(len(ids))]
    table = dict(zip(names, ids, strict=True))
    encoder = make()
    verify(encoder, table, values)
    table.update(zip(names, ids[1:] + ids[:1], strict=True))
    verify(encoder, table, values)
    for count in (90, 65, 64, 12, 1, 129):
        # Extra supplied values must not make dropped IDs stay active.
        table.clear()
        table.update(zip(names[:count], ids[:count], strict=True))
        verify(encoder, table, values)

    # The complete result exceeds the saved-output limit even though all
    # rows share a single payload. Repeat, change an alias, then remove all.
    encoder = make()
    values = {1: {"text": "\ufeff\udf00" * 200}, 2: False}
    table = dict.fromkeys(names[:32], 1)
    verify(encoder, table, values)
    verify(encoder, dict(reversed(list(table.items()))), deepcopy(values))
    table[names[0]] = 2
    verify(encoder, table, values)
    verify(encoder, {}, values)


def check():
    history = []

    def verify(encoder, table, values):
        before = repr((table, values))
        expected = _reference(table, values)
        actual = encoder.encode(table, values)
        if type(actual) is not bytes or actual != expected:
            raise AssertionError(f"incorrect bytes at snapshot {len(history)}")
        if repr((table, values)) != before:
            raise AssertionError("input contents or insertion order changed")
        history.append((actual, expected))

    a, b = make(), make()
    table, values = {}, {}
    verify(a, table, values)
    verify(a, table, values)
    payload = {"z": 0, "a": True}
    table.update({"copy": 0, "base": 0, "third": 1})
    values.update({0: payload, 1: None, 99: "unused"})
    verify(a, table, values)
    verify(b, table, {0: "other", 1: False})
    verify(a, table, values)
    table["copy"], table["third"] = 1, 0
    verify(a, table, values)
    verify(b, table, {1: False, 0: "other"})

    # Reuse a payload object under a new ID with the same Python hash as 0.
    # The two dictionaries compare equal but their JSON key orders differ.
    collision = sys.hash_info.modulus
    del values[0]
    payload.clear()
    payload.update({"a": True, "z": 0})
    values[collision] = payload
    table["base"] = table["third"] = collision
    verify(a, table, values)
    table["renamed"] = table.pop("base")
    verify(a, table, values)
    table.clear()
    values.clear()
    verify(a, table, values)
    table.update({"base": 0, "copy": 0, "third": 1})
    values.update({0: {"z": 0, "a": True}, 1: None})
    verify(a, table, values)

    deep = "leaf\udfff"
    for i in range(32):
        deep = [deep] if i % 2 else {"\ud800": deep}
    # The surrogate pair and the supplementary character have identical
    # escaped spellings, yet their unescaped names sort separately.
    names = ["", "\x00", '\n"],["', 'a"b', "\\", "a", "é", "e\u0301",
             "\u2028", "\ud800", "\ud83d\ude42", "\udfff", "\ue000", "\U0001f642"]
    data = [None, False, 0, True, 1, -(10**18), 10**18, [], {}, deep,
            "pair", "\b\f\n\r\t\\\"/", {"Ω": "\udfff"}, "single"]
    versions = {2**100 + i: value for i, value in enumerate(data)}
    mapping = dict(reversed(list(zip(names, versions, strict=True))))
    c = make()
    verify(c, mapping, versions)
    verify(c, dict(sorted(mapping.items())), deepcopy(versions))
    for version in versions:
        verify(c, {"same": version}, {version: deepcopy(versions[version])})

    _boundaries(verify)
    for seed in (1, 2):
        _generated(seed, verify)
    if any(actual != expected for actual, expected in history):
        raise AssertionError("earlier output changed")
    return len(history)


if __name__ == "__main__":
    print(f"OK, {check()} exact JSON snapshots")
