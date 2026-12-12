"""Standalone differential checks using only the public make/apply interface."""

import json
from copy import deepcopy
from random import Random

if __package__:
    from .candidate import make
else:
    from candidate import make


def snapshot(state):
    rows = [[name, state[name]] for name in sorted(state)]
    return (json.dumps(rows, ensure_ascii=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("ascii")


def identical(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return tuple(a) == tuple(b) and all(identical(a[k], b[k]) for k in a)
    if type(a) is list:
        return len(a) == len(b) and all(identical(x, y) for x, y in zip(a, b))
    return a == b


class Trial:
    def __init__(self):
        self.encoder = make()
        self.state = {}
        self.history = []

    def frame(self, changes, removed=()):
        supplied = deepcopy(changes)
        for name in removed:
            self.state.pop(name, None)
        self.state.update(supplied)
        expected = snapshot(self.state)
        actual = self.encoder.apply(changes, removed)
        assert identical(changes, supplied), "the supplied dictionary changed"
        assert type(actual) is bytes
        if actual != expected:
            raise AssertionError(("snapshot mismatch", len(self.history),
                                  len(actual), len(expected)))
        self.history.append((actual, expected))
        return actual

    def finish(self):
        assert all(actual == expected for actual, expected in self.history)


def edge_edits():
    t = Trial()
    assert t.frame({}) == b"[]\n"
    assert t.frame({}, ("", "", "missing")) == b"[]\n"
    t.frame(dict(zip("acegikm", range(7))))
    t.frame({"m": None, "h": "\\", "e": "\0", "d": [[1], [2]], "b": 0},
            tuple("aaegkmb"))
    t.frame({"j": "\n", "c": 0}, tuple("bdhim"))
    assert t.frame({"": False}, tuple("cejj")) == b'[["",false]]\n'
    assert t.frame({}, ("", "")) == b"[]\n"
    t.frame({"": 0}, ("",))
    t.frame({"": None, "b": True, "a": 10**18, "z": -10**18})
    t.frame({"d": 1, "aa": -2}, ("b", "b", "absent"))
    t.frame({}, tuple(t.state))
    t.finish()


def raw_names():
    pair, scalar, between = "\ud83d\ude00", "\U0001f600", "\ue000"
    t = Trial()
    before = t.frame({pair: 1})
    assert t.frame({scalar: 1}, (pair,)) == before
    t.frame({between: 2})
    t.frame({pair: True}, (scalar, scalar))
    t.frame({scalar: False})
    marker = ',["",1000000000000000001],'
    nested = {scalar: 1, pair: 2, "": ["", 10**18], marker: [[1], [2]]}
    deep = nested
    for _ in range(28):
        deep = [deep]
    names = ["", scalar, pair, between, "\udfff", "\ud800", "\t", "\n", "\0",
             marker, "\\u0000", "],[[", " \r", "𝄞", '"', "\\", "é", "e\u0301"]
    t.frame({k: [k, nested, marker] for k in names})
    t.frame({k: [marker, nested, 2] for k in reversed(names)}, (pair, scalar))
    t.frame({scalar: deep})
    t.frame({pair: "A", "": [marker, marker]}, ("\\", "\n", pair))
    t.frame({k: deep if k == marker else 0 for k in t.state})
    # Equal cardinality, different final raw name.
    replacement = dict(t.state)
    replacement.pop(max(replacement))
    replacement["\U0010ffff"] = None
    t.frame(replacement)
    t.frame({}, (pair, pair, "nonexistent"))
    t.finish()


def mutable_payloads():
    t = Trial()
    other = Trial()
    box = {"x": [1, False], "y": {"u": 0, "v": 1}}
    changes = {"a": box, "b": box}
    first = t.frame(changes)
    changes.clear()
    box["x"][:] = [True, 0]
    box["y"] = {"v": True, "u": False}
    assert t.frame({}) == first
    other.frame({"b": box})
    assert t.frame({"b": box}, ("b", "b", "missing")) != first
    box["x"].append("],[")
    t.frame({"c": None}, ("a", "c"))
    other.frame({})
    changes.update({str(i): [box] for i in range(130)})
    t.frame(changes)
    box.clear()
    t.frame({"0": [box]})
    changes.clear()
    t.frame({})
    other.frame({})
    t.finish()
    other.finish()


def ranges():
    t = Trial()
    base = {f"r{i:04d}": [i] for i in range(1600)}
    t.frame(base)
    t.frame({k: {"x": v, "y": "?"} for k, v in base.items()})
    # Many names in one gap, a whole page disappearing, both endpoints moving.
    t.frame({f"r0500-{i}": "a" * (i % 13) for i in range(90)})
    t.frame({"": True, "r1000": ["z" * 800], "zz": None}, tuple(base)[96:144])
    t.frame({"r0000": -1, "r1599": False}, ("", "zz"))
    t.frame({}, tuple(t.state))
    t.finish()

    t = Trial()
    names = [f"{i:03d}" for i in range(480)]
    t.frame(dict.fromkeys(names, 0))
    t.frame(dict.fromkeys(names, ["a", "b"]))
    for i in range(47):
        t.frame({}, tuple(names[i:i + 9 * 48:48]))
    t.frame({"479": 9, "000": 0}, ("047", "047"))
    t.finish()


def varied(seed):
    rng = Random(seed)
    names = [f"n{i:03d}" for i in range(240)] + ["", "雪", "\ud800", "\udc00"]
    t = Trial()
    t.frame({k: [k, 0] for k in names[:185]})
    changes = {}
    for step in range(140):
        changes.clear()
        count = rng.choice((0, 1, 2, 4, 9, 30, 80))
        picked = list(t.state) if step % 17 == 0 else rng.choices(names, k=count)
        for k in picked:
            changes[k] = rng.choice((None, True, 1, -7, k, [k, step],
                                     {"b": [step, False], "a": "x" * (step % 8)}))
        removed = tuple(rng.choices(names, k=rng.choice((0, 0, 1, 2, 5, 25))))
        t.frame(changes, removed)
    changes.clear()
    t.frame({})
    t.finish()


if __name__ == "__main__":
    edge_edits()
    raw_names()
    mutable_payloads()
    ranges()
    for seed in (1, 2):
        varied(seed)
    print("Passed exact snapshots, escape collisions, mutation, range edits and mixed streams.")
