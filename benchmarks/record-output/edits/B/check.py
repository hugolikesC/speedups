"""Differential checks for complete JSON snapshots produced from edits."""

from copy import deepcopy
from itertools import product
import json
from random import Random

from candidate import make


def _shape(value):
    """Preserve payload order, scalar types and container identities."""
    if type(value) is dict:
        return id(value), tuple((k, _shape(v)) for k, v in value.items())
    if type(value) is list:
        return id(value), tuple(map(_shape, value))
    return type(value), value


def verify(make):
    """Return the number of edit frames verified against full serialization."""
    replies = []

    def stream():
        encoder = make()
        state, changes = {}, {}

        def step(writes=(), removed=()):
            # The producer reuses a single dictionary throughout this stream.
            changes.clear()
            changes.update(writes)
            before = _shape(changes)
            for name in removed:
                state.pop(name, None)
            state.update(deepcopy(changes))
            rows = [[name, state[name]] for name in sorted(state)]
            text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
            expected = text.encode("ascii") + b"\n"
            actual = encoder.apply(changes, removed)
            if _shape(changes) != before:
                raise AssertionError("modified caller input")
            if type(actual) is not bytes or actual != expected:
                raise AssertionError(f"incorrect snapshot at call {len(replies) + 1}")
            replies.append((actual, expected))
            changes.clear()

        return step

    step, other = stream(), stream()
    step()
    step({}, ("", "", "absent"))
    trap = ',"",1000000000000000001,'
    leaf = ["", "0.0", trap, "\0", {trap: [",", '"', "\n", "\\"]}]
    shared = {"z": [leaf], "a": {"": leaf}}
    step({"": shared, "alias": shared, "leaf": leaf})
    other({"": "independent"})
    leaf[-1][trap].append("later")
    shared["z"].append(17)
    step()
    step({"unrelated": None})
    step({"": shared}, ("", "", "absent"))
    shared.clear()
    leaf.clear()
    step({"leaf": leaf})
    step({}, ("leaf", "alias", "alias", "unrelated", ""))
    other()

    # Distinct raw names can have the same ASCII JSON spelling.
    pair, scalar = "\ud83d\ude00", "\U0001f600"
    names = ("", "\0", "\\u0000", ",", "0.0", trap, '"', "\n", "é", "e\u0301",
             "\ud800", pair, "\udfff", "\ue000", scalar, "\U0010ffff")
    step({k: [i, k] for i, k in enumerate(reversed(names))})
    step({pair: {scalar: 1, pair: 2}, scalar: [pair, scalar]}, (pair, pair, scalar))
    step({}, (scalar,))
    step({scalar: "restored"}, (pair,))
    step({pair: "restored"})

    # Every initial, removed and written subset. Make colliding names carry
    # distinct values, so exchanging their positions changes the reply.
    trio = ("", pair, scalar)
    subsets = [tuple(k for i, k in enumerate(trio) if mask & (1 << i))
               for mask in range(8)]
    for start, drops, writes in product(subsets, repeat=3):
        swap = stream()
        swap({k: trio.index(k) for k in start})
        swap({k: 10 + trio.index(k) for k in reversed(writes)}, drops * 2)

    deep = trap
    for j in range(32):
        deep = [deep] if j % 2 else {"": deep}
    for value in (False, 0, True, 1, None, "", [], {}, {"z": 1, "a": 2},
                  {"a": 2, "z": 1}, -10**18, 10**18, deep, deep):
        step({"": value})
    for i in range(3 * len(names)):
        key = names[(5 * i) % len(names)]
        victim = names[(3 * i + 1) % len(names)]
        removed = (victim, key, victim) if i % 3 else (victim, victim)
        step({key: [i, {victim: trap, "\0x": ""}]}, removed)
    step({}, names + names)
    step()
    other({}, ("", ""))
    other({"": False})
    other({"": 0})
    other({"": 0})
    other({"x": "next"}, ("", ""))
    other({}, ("x",))

    # Delimiter-like text, both in the scalar path and nested in arrays.
    bits = ["", trap, "1000000000000000001", '""', '\\"', ",", ",\0],[",
            "\ud802", "\udfff", "\r\n", '"],["', ",0.0,"]
    literals = [x + y for x in bits for y in bits]
    keys = [f"{i:04}{s}" for i, s in enumerate(literals)]
    step(zip(keys, literals))
    step((k, {"": ["", 10**18, s, None], s: [False, 0]})
         for k, s in reversed(list(zip(keys, literals))))
    step({}, tuple(keys) * 2)

    # A few edits on either side of a page boundary, then changes that
    # invalidate both cached positions and the old grouping of the output.
    names = [f"key-{i:04d}" for i in range(1153)]
    for n in (15, 16, 17, 63, 64, 65, 127, 128, 129, 256, 1153):
        patch = stream()
        table = {name: i for i, name in enumerate(reversed(names[:n]))}
        patch(table)
        patch(reversed(list(table.items())), (names[0], names[0]))
        patch({names[0]: None})
        patch({names[n - 1]: ["", trap]})
        patch({names[i]: i + 70 for i in range(0, n, 64)})
        patch({names[i]: i + 80 for i in range(0, n, 64)})
        if n == 1153:
            patch({names[i * 64]: [i, "first"] for i in range(17)})
            patch({names[i * 64 + 1]: [i, "again"] for i in range(18)})
            patch({names[64]: None}, (names[0],) * 16)
            patch({names[0]: True})
        patch({"": "first", "zzz": "last"}, (names[1], names[1], "missing"))
        patch({names[1]: {}}, ("", "zzz", names[1]))
        patch([(k, True) for k in names[:16]] + [("late", [trap])])
        patch(table, tuple(names) + ("late",))
        patch({**table, "new": 1}, ("absent",))
        patch({**table, "newer": 2}, ("new",))
        patch({}, ("newer",))
        patch({}, tuple(table))

    # Reuse nested input after each call while changing the active key set.
    rng = Random(1781)
    pool = names[:100] + bits
    for _ in range(80):
        k = rng.choice([0, 1, 3, 15, 16, 17, 32, 100])
        removed = tuple(rng.choices(pool, k=rng.randrange(10)))
        field = {"b": [None, rng.choice(bits)], "a": rng.randrange(10)}
        step(((s, field) for s in rng.sample(pool, k)), removed)
        field["b"].clear()
        field.clear()
    step()
    if any(got != expected for got, expected in replies):
        raise AssertionError("a subsequent edit changed a previous reply")
    return len(replies)


if __name__ == "__main__":
    print("OK.", verify(make), "frames matched full JSON after each edit.")
