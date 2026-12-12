"""Black-box checks against a literal full rebuild. Run with python3 -B check.py."""

from collections import deque
from copy import deepcopy
import json
from random import Random
import sys

from candidate import make


def text(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


class Trial:
    def __init__(self):
        self.encoder = make()
        self.state = {}
        self.history = deque(maxlen=10)
        self.steps = 0

    def step(self, changes, removed=()):
        before = text(changes)
        for name in removed:
            self.state.pop(name, None)
        self.state.update(deepcopy(changes))
        expected = (text([[k, self.state[k]] for k in sorted(self.state)]) + "\n").encode("ascii")
        result = self.encoder.apply(changes, removed)
        self.steps += 1
        if type(result) is not bytes or result != expected:
            raise AssertionError(f"wrong snapshot on frame {self.steps}")
        if before != text(changes):
            raise AssertionError("encoder modified the caller's edits")
        if any(old != wanted for old, wanted in self.history):
            raise AssertionError("an old reply changed")
        self.history.append((result, expected))
        return result


def semantics():
    t, u = Trial(), Trial()
    t.step({})
    t.step({}, ("", "missing", "missing"))
    t.step({"": None, "x": False, "y": 1, "z": {"b": 1, "a": 2}})
    t.step({"x": 0, "y": True, "z": {"a": 2, "b": 1}}, ("x", "x"))
    t.step({"": None}, ("", "", "gone"))
    t.step({}, ("", "", "x", "y", "z"))

    shared = [{"nested": [3, True]}, {"a": 5, "b": 6}]
    changes = {"a": shared, "b": shared}
    original = t.step(changes)
    u.step(changes)
    shared[0]["nested"].append(None)
    shared[1]["a"] = shared[1].pop("a")
    changes.clear()
    if t.step({}) != original:
        raise AssertionError("caller mutation leaked into an empty update")
    t.step({"a": shared})
    shared.clear()
    t.step({"c": shared}, ("a", "b", "b"))
    u.step({"a": shared})
    t.step({}, tuple(t.state))
    u.step({})

    paired, scalar = "\ud800\udc00", "\U00010000"
    collision = {scalar: "scalar", paired: "pair", "\ue000": "middle"}
    t.step({**collision, "": 10**18, "\udfff": -(10**18), "\ud800": "lone",
            'quote"\\\n': [chr(i) for i in range(128)], "α": "e\u0301"})
    t.step({scalar: False}, (paired, paired))
    t.step({paired: [1]}, (scalar, paired))
    t.step({scalar: None}, ("\ud800",))
    t.step({}, tuple(t.state))

    # Real row separators also occur inside this payload. A decoder round
    # trip would lose one nested key because both encode to the same escape.
    deep = "bottom"
    for _ in range(32):
        deep = [deep]
    t.step({"x": [["one"], ["two"], collision], "tail],[": "],[", "deep": deep,
            "edge": "\ud83d\ude00", "": False})
    t.step({"edge": 0})
    t.step({"": "],["}, ("tail],[", "tail],["))

    # A different raw name crosses a run boundary without changing a byte.
    t.step({}, tuple(t.state))
    base = {f"k{i:02d}": i for i in range(31)}
    reply = t.step({**base, paired: 7, "\U00020000": 8})
    if t.step({scalar: 7}, (paired,)) != reply:
        raise AssertionError("equal escapes should give equal bytes here")
    t.step({}, (paired,))
    t.step({"\ue000": 9})
    t.step({}, (scalar,))
    return t.steps + u.steps


def layouts():
    t = Trial()
    for n in (1, 15, 16, 31, 32, 33, 63, 64, 65, 127, 128, 129, 257):
        names = [f"item/{i:04d}" for i in range(n)]
        t.step({k: [i] for i, k in enumerate(reversed(names))})
        updated = {k: {"x": i} for i, k in enumerate(names)}
        t.step(updated)
        t.step(dict(reversed(list(updated.items()))))
        t.step(updated, (names[-1],))
        # Same count, different membership. The missing name sorts last.
        t.step({k: False for k in names[:-1] + ["zz"]})
        t.step({"": [], "xx": {}, names[0]: "restored"},
               (names[0], names[-1], names[-1], "zz", "zzz"))
        t.step({k: True for k in reversed(names)}, tuple(t.state))
        t.step({}, tuple(names[n // 4:3 * n // 4]))
        t.step({}, tuple(t.state) * 2)

    t.step({f"r{i:04d}": i for i in range(192)})
    burst = {f"r0030/{i:04d}": i for i in reversed(range(640))}
    burst.update({f"r0100/{i:04d}": -i for i in reversed(range(160))})
    burst.update({"r0030": True, "r0031": [], "r0032": 0})
    t.step(burst, ("r0031", "r0031", "r0127"))
    t.step({"r0030/0355": None, "r0059/1": -7}, tuple(list(burst)[::2]))
    t.step({}, tuple(k for k in t.state if "/" in k))
    huge = "\U00010400\x00" * 4000
    t.step({"r0064": huge})
    t.step({"r0063": [huge], "r0065": 1, "r0064": None})
    t.step({"r0063": 2, "r0064": [True]}, ("r0065",))
    t.step({k: huge if k.endswith("00") else True for k in t.state})
    t.step({"r0001": {"edited": True}})
    t.step({}, tuple(t.state))
    return t.steps


def wide_batches():
    t = Trial()
    names = [f"book/{i:04d}" for i in range(385)]
    t.step({k: {"title": "Example", "tags": ["a", "b"], "id": i}
            for i, k in enumerate(names)})
    edits = {k: {"new": i, "label": "still in stock"}
             for i, k in enumerate(reversed(names[:257]))}
    t.step(edits)
    t.step(edits)
    # A false delimiter appears in the second group. Check the completed
    # prefix, rejected group and final element of the edit list together.
    edits[names[80]] = [["a"], ["b"]]
    edits[names[0]] = "changed tail"
    edits[names[256]] = "changed head"
    t.step(edits)
    t.step({names[19]: 7, "a": -3, names[18]: {"after insert": True}})
    t.step({k: i for i, k in enumerate(names[100:200])})
    t.step({names[167]: "after removal"}, ("a", names[166], names[166]))
    t.step({k: [i] for i, k in enumerate(names[200:300])})
    t.step({names[180]: "y" * 24000})
    t.step({names[181]: 8}, (names[180],))
    t.step({}, tuple(t.state))
    return t.steps


def randomized(seed, steps):
    rng = Random(seed)
    t = Trial()
    names = [f"p{i:04d}" for i in range(250)]
    names.extend(["", "\x00", "\udbff", "\udfff", "\U0010ffff", "\udbff\udfff", "],["])
    values = [None, False, 0, True, 1, -10**18, 10**18, "", "],[", "é", "\udfff",
              ["\x00", {"b": 1, "a": 0}], [["a"], ["b"]], {"x": [None]}]
    for _ in range(steps):
        active = list(t.state)
        if active and rng.randrange(12) == 0:
            rng.shuffle(active)
            keys = active
        else:
            keys = rng.sample(names, rng.choice([0, 1, 1, 2, 4, 16, 80]))
        removed = tuple(rng.choices(names, k=rng.choice([0, 0, 1, 6, 48])))
        edits = {k: rng.choice(values) for k in keys}
        if keys and rng.randrange(4) == 0:
            removed += (keys[0], keys[0])
        t.step(edits, removed)
        edits.clear()
    t.step({}, tuple(t.state))
    return t.steps


def retention():
    if not hasattr(sys, "getrefcount"):
        return
    encoder = make()
    inner = [1, 2]
    item = {"a": inner}
    changes = {"a": item, "b": 4}
    before = sys.getrefcount(inner), sys.getrefcount(item), sys.getrefcount(changes)
    encoder.apply(changes, ())
    encoder.apply({"b": item}, ())
    after = sys.getrefcount(inner), sys.getrefcount(item), sys.getrefcount(changes)
    if after != before:
        raise AssertionError("caller-owned reference retained")


if __name__ == "__main__":
    total = semantics() + layouts() + wide_batches() + randomized(7593, 500)
    retention()
    print(f"OK. {total} exact snapshots, independent instances and retention checks.")
