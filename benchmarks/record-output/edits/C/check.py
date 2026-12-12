"""Differential tests for edit ordering, detached payloads and row boundaries."""

import json
import random
from copy import deepcopy

from candidate import _PAGE, make


def wire(state):
    rows = [[k, state[k]] for k in sorted(state)]
    return (json.dumps(rows, ensure_ascii=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("ascii")


class Trial:
    def __init__(self):
        self.encoder = make()
        self.state = {}
        self.saved = []

    def step(self, changes, removed=()):
        before = tuple(changes), wire(changes)
        for key in removed:
            self.state.pop(key, None)
        self.state.update(deepcopy(changes))
        actual = self.encoder.apply(changes, removed)
        expected = wire(self.state)
        assert type(actual) is bytes and actual == expected
        assert before == (tuple(changes), wire(changes))
        self.saved.append((actual, expected))
        self.inspect()
        return actual

    def inspect(self):
        enc = self.encoder
        assert enc._size == len(self.state)
        if enc._cold is not None:
            assert list(enc._cold) == sorted(self.state)
            assert all(v is None for v in enc._cold.values())
            assert enc._pages is enc._ends is enc._chunks is None
        else:
            pages = enc._pages
            assert pages and all(pages)
            if enc._chunks is not None:
                assert len(enc._chunks) == 2 * len(pages) + 1
                assert b"".join(enc._chunks) == enc._answer
            assert [key for p in pages for key in p] == sorted(self.state)
            assert enc._ends == [next(reversed(p)) for p in pages]
            for page in pages:
                for key, part in page.items():
                    row = json.dumps([key, self.state[key]], separators=(",", ":"))
                    assert type(part) is bytes and part == row[2:-1].encode("ascii")

    def finish(self):
        assert all(actual == expected for actual, expected in self.saved)


def tricky():
    t = Trial()
    assert t.step({}) == b"[]\n"
    t.step({}, ("", "missing", "missing"))
    shared = {"x": [True], "y": 0}
    batch = {"a": shared, "b": shared}
    previous = t.step(batch)
    batch.clear()
    shared["x"][0] = 1
    shared["x"] = shared.pop("x")
    assert t.step({}) == previous
    t.step({"a": shared, "c": False}, ("ghost", "a", "a", "ghost"))
    shared["x"].append(5)
    t.step({"a": shared}, ("a",))
    t.step({"d": None}, ("a", "a", "ghost"))
    t.step({"": -10**18, "q": 10**18}, ("b", "c", "d"))
    t.step({"q": 0, "": 1})
    t.step({"q": False})
    t.step({}, ("", "", "q"))

    # Two distinct raw keys can have identical ASCII JSON escapes.
    pair, middle, point = "\ud800\udc00", "\ue000", "\U00010000"
    nested = {pair: 0, point: 1, "tail],[": [[0], ["x"], ["y"]]}
    deep = None
    for _ in range(16):
        deep = [{"": deep}]
    names = [point, middle, pair, "", "\0", "\x7f", "a\n", "a\\n", "a\\",
             '"', "\ud800", "\udfff", "e\u0301", "\xe9", "end],["]
    batch = {key: i for i, key in enumerate(names)}
    batch["alias"] = nested
    batch["deep"] = deep
    t.step(batch)
    nested.clear()
    t.step({middle: [True, 1]})
    t.step({}, (pair, pair))
    t.step({pair: {"z": 1, "a": 2}}, (point, pair))
    t.step({pair: {"a": 2, "z": 1}})
    t.step({k: [["x"], [k]] for k in names})
    t.step({"x": "tail],["}, tuple(t.state))
    t.step({}, ("x",))
    t.finish()


def ambiguous_rows():
    # Both the ordinary and temporary separators can occur inside a string
    # or array. Decoding and serializing a row again would drop one key here.
    pair, point = "\ud800\udc00", "\U00010000"
    nested = {pair: "first", point: "second"}
    t = Trial()
    names = ["end],[", "end],null,[", "a", "b", "c", "d", "e", "f"]
    t.step({k: [nested, [1], ["z"]] for k in names})
    assert t.encoder._cold is not None
    t.step({k: [[0], None, ["x"], nested] for k in names[:3]})
    assert t.encoder._framed
    nested.clear()
    t.step({k: "end],null,[" for k in names[3:7]})
    t.step({"": None, "b": True, "d": -10**18}, ("d", "b", "b", "missing"))
    t.step({}, tuple(names))
    t.step({}, ("",))
    t.finish()


def reshaping():
    t = Trial()
    size = 3 * _PAGE + 9
    base = {f"k{i:04d}": [i] for i in reversed(range(size))}
    t.step(base)
    t.step({k: {"x": v} for k, v in base.items()})
    t.step({"k0000": None})
    t.step({f"k{i:04d}": i for i in range(size // 2)})
    t.step({"k0001": 3})
    # Insertions before the first key, across old boundaries, and at the end.
    for i in range(_PAGE + 5):
        t.step({f"!{i}": i, f"k{i:04d}+": True, f"z{i}": str(i)})
    t.step({}, tuple(sorted(t.state)[_PAGE:3 * _PAGE]))
    keep = next(iter(t.state))
    t.step({}, tuple(k for k in t.state if k != keep))
    t.step({"new": []}, ("absent", keep, keep, "new"))
    t.step({}, ("new",))
    t.finish()


def local_changes():
    t = Trial()
    t.step({f"x{i:04d}": i for i in range(6 * _PAGE + 5)})
    t.step({"x0000": -1})
    enc = t.encoder
    saved_page = enc._pages[3]
    saved_chunk = enc._chunks[7]
    for i in range(_PAGE + 1):
        t.step({f"early-{i:03d}": i})
    t.step({}, tuple(enc._pages[0]))
    pos = next(i for i, page in enumerate(enc._pages) if page is saved_page)
    assert enc._chunks[2 * pos + 1] is saved_chunk

    # One small change between bursts should leave the large page in place.
    t.step({f"x{i:04d}": -i for i in range(2 * _PAGE)})
    assert len(enc._pages) == 1
    t.step({"x0001": -9})
    assert len(enc._pages) == 1
    t.step({"x0002": -8})
    assert len(enc._pages) > 1
    t.finish()


def random_frames(seed):
    rng = random.Random(seed)
    names = [f"n{i:03d}" for i in range(5 * _PAGE)] + ["", "\udfff", "]["]
    t = Trial()
    for frame in range(120):
        count = rng.choice((0, 1, 2, 5, _PAGE, len(names) // 2, len(names)))
        changes = {}
        for key in rng.sample(names, count):
            number = rng.randrange(-20, 21)
            changes[key] = rng.choice((number, bool(number), None, [key, number],
                                       {"a": number, "z": key}, [["a"], [number]],
                                       "quote\"\\\n", "end],[", [[number], [key]]))
        removed = tuple(rng.choices(names, k=rng.choice((0, 1, 2, 12, len(names)))))
        if frame % 17 == 0:
            removed = tuple(t.state) + removed
        t.step(changes, removed)
        changes.clear()
    t.finish()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    tricky()
    ambiguous_rows()
    reshaping()
    local_changes()
    random_frames(1)
    random_frames(2)
    print("All edit, isolation, boundary and replay checks passed.")
