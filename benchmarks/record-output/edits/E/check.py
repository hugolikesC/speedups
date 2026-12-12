"""Compare every reply with an independent, fully rebuilt JSON snapshot."""

import json
from copy import deepcopy
from random import Random

from candidate import make


class Stream:
    def __init__(self):
        self.encoder = make()
        self.state = {}
        self.history = []

    def frame(self, changes, removed=()):
        before = repr(changes)
        for name in removed:
            self.state.pop(name, None)
        self.state.update(deepcopy(changes))
        rows = [[k, self.state[k]] for k in sorted(self.state)]
        text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        expected = (text + "\n").encode("ascii")
        actual = self.encoder.apply(changes, removed)
        if repr(changes) != before:
            raise AssertionError("apply modified its input")
        if type(actual) is not bytes:
            raise AssertionError("apply must return plain bytes")
        if actual != expected:
            paired = enumerate(zip(actual, expected))
            i = next((j for j, (a, b) in paired if a != b), min(len(actual), len(expected)))
            raise AssertionError(
                f"frame {len(self.history)} differs at byte {i}, "
                f"got {actual[i:i+40]!r}, expected {expected[i:i+40]!r}"
            )
        self.history.append((actual, expected))

    def finish(self):
        if any(reply != expected for reply, expected in self.history):
            raise AssertionError("a previous reply changed")
        return len(self.history)


# The first two names escape identically. The third sorts between them.
PAIR, SCALAR, MIDDLE = "\ud83d\ude00", "\U0001f600", "\ue000"
NAMES = (PAIR, SCALAR, MIDDLE, "", "\ud800", "\udfff", "a", "a\n", "a\\n",
         '"]],[', "\0", "9", "10", "e\u0301", "\u00e9", "東京", "\U0010ffff")


def _boundaries():
    s = Stream()
    s.frame({})
    s.frame({}, ("gone", "gone"))
    s.frame({"": None})
    s.frame({SCALAR: "scalar", MIDDLE: "middle", PAIR: "pair"})
    s.frame({PAIR: "replaced"}, ("", PAIR, PAIR, "missing"))
    s.frame({SCALAR: 0}, (PAIR, MIDDLE))
    s.frame({PAIR: 1, MIDDLE: 2}, (SCALAR,))
    s.frame({k: [i, k] for i, k in enumerate(reversed(NAMES))})
    s.frame({}, NAMES + NAMES)
    for value in (0, False, 0, 1, True, 1, {"a": [False], "b": 0},
                  {"a": [0], "b": False}, {"b": False, "a": [0]}):
        s.frame({"item": value})
        s.frame({"item": deepcopy(value)})
    deep = [-(10**18), 10**18, None, True, '"\\\n\t\r\b\f\x00\x1f']
    for i in range(31):
        deep = [deep] if i % 2 else {"": deep}
    s.frame({"item": deep}, ("item",))
    s.frame({}, ("item",))
    return s.finish()


def _reuse():
    a, b = Stream(), Stream()
    leaf = {"list": [0, {"k": "old"}]}
    edits = {"p": leaf, "q": [leaf, leaf]}
    a.frame(edits)
    leaf["list"][1]["k"] = "new"
    edits.pop("q")
    b.frame(edits)
    a.frame({})
    a.frame(edits)
    leaf["list"].append(False)
    edits["q"] = leaf
    b.frame(edits, ("p", "p"))
    edits.clear()
    leaf.clear()
    a.frame(edits, ("p",))
    b.frame(edits)
    a.frame({"p": leaf})
    b.frame({}, ("q",))
    a.frame({})
    return a.finish() + b.finish()


def _batch_edges():
    s = Stream()
    tricky = ['0.0,"",', '0.0,', '"",', ',"",0.0,', "", None, 0, True,
              ['",', '""', '],["', "\\", "\udc00"]]
    names = [f'key-{i:03d}/0.0,"",' for i in range(129)]
    # Force two full groups and a single-row final group. Some payloads
    # share mutable descendants, including delimiter lookalikes.
    writes = {name: [i, tricky] for i, name in enumerate(reversed(names))}
    s.frame(writes)
    s.frame(deepcopy(writes), tuple(names) * 2)
    tricky[-1].append(17)
    s.frame({})
    s.frame({}, ("missing",) * 33)
    for width in (32, 33, 64, 65, 129):
        update = {k: {"value": [k, tricky]} for k in names[:width]}
        s.frame(update, (names[0], names[0]))
        s.frame(update)
    # Mix primitive and nested types in each encoding order.
    mixed = {k: tricky[i % len(tricky)] for i, k in enumerate(names)}
    mixed[names[-1]] = {"payload": tricky}
    s.frame(mixed)
    s.frame(dict(reversed(list(mixed.items()))), tuple(names))
    s.frame({}, tuple(names[::2]) * 2)
    s.frame({PAIR: None, MIDDLE: True}, tuple(names))
    s.frame({SCALAR: None}, (PAIR,))
    s.frame({}, (PAIR,))
    s.frame({}, (SCALAR, MIDDLE))
    s.frame({"": [tricky], "end": "\u2603" * 20000})
    s.frame({"": False})
    s.frame({}, ("end",))
    return s.finish()


def _random(seed):
    rng = Random(seed)
    s = Stream()
    pool = NAMES + (None, True, False, -1, 0, 1, -(10**18), 10**18)
    for _ in range(48):
        removed = tuple(rng.choices(NAMES, k=rng.randrange(5)))
        changes = {}
        for key in rng.choices(NAMES, k=rng.randrange(6)):
            value = rng.choice(pool)
            if rng.randrange(2):
                value = {rng.choice(NAMES): [value, rng.choice(pool)]}
            changes[key] = value
        s.frame(changes, removed)
    return s.finish()


def check():
    return _boundaries() + _reuse() + _batch_edges() + _random(1) + _random(2)


if __name__ == "__main__":
    print(f"OK, {check()} exact snapshots")
