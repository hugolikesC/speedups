"""Offline differential checks. Run with Python 3.10+ and no third-party packages."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from weakref import ref

sys.path.insert(0, str(Path(__file__).resolve().parent))
import one
import two
import three


def require(ok, problem):
    if not ok:
        raise AssertionError(problem)


def scalar(x):
    require(x is None or (type(x) is int and abs(x) <= 10**18) or
            (type(x) in (bytes, str) and len(x) <= 2048), "scalar outside contract")


class Pair:
    """Keep one specialist beside a recursive oracle that forgets every answer per page."""

    def __init__(self, mod, initial, count):
        self.state = list(initial)
        self.count = count
        self.compute = mod.compute
        self.engine = mod.special(initial, count, self.compute)
        self.reached = 0
        self.saved = []

    def read(self, index):
        require(type(index) is int and 0 <= index < len(self.state), "read index")
        return self.state[index]

    def ask(self, q):
        require(type(q) is int and 0 <= q < self.stack[-1], "non-descending question")
        if q not in self.memo:
            self.stack.append(q)
            self.heights.append(1)
            answer = self.compute(q, self.read, self.ask)
            scalar(answer)
            self.stack.pop()
            self.memo[q] = answer, self.heights.pop()
        value, depth = self.memo[q]
        self.heights[-1] = max(self.heights[-1], depth + 1)
        return value

    def page(self, edits, requests, literal=None):
        self.memo, self.stack, self.heights = {}, [self.count], [0]
        before = tuple(edits.items())
        for i, value in before:
            require(type(i) is int and 0 <= i < len(self.state), "edit index")
            scalar(value)
            self.state[i] = value
        expected = tuple(map(self.ask, requests))
        self.reached += len(self.memo)
        require(self.heights[0] <= 25, "path exceeds 24 calls")
        if literal is not None:
            require(expected == literal, "literal example")
        supplied = edits.copy()
        got = self.engine.apply(supplied, requests)
        require(tuple(supplied.items()) == before, "edit mutation")
        supplied.clear()
        require(type(got) is tuple and len(got) == len(expected), "response layout")
        require(all(type(a) is type(b) and a == b for a, b in zip(got, expected)),
                "specialist disagrees with recursive answers")
        self.saved.append((got, expected))
        return got

    def finish(self):
        require(all(a == b for a, b in self.saved), "old result changed")
        weak = ref(self.engine)
        del self.engine
        if sys.implementation.name == "cpython":
            require(weak() is None, "specialist retained after release")


def stream(mod, seed):
    mapping = mod.cases(seed)
    require(type(mapping) is dict and len(mapping) == 1, "one application expected")
    (name, case), = mapping.items()
    require(re.fullmatch(r"[a-z]+(-[a-z]+){1,2}", name), "case name")
    initial, count, compute, frames = case
    require(type(case) is tuple and type(initial) is tuple and type(count) is int and
            compute is mod.compute and type(frames) is list, "case layout")
    require(1100 <= len(initial) <= 16384 and 1100 <= count <= 16384, "case size")
    require(64 <= len(frames) <= 160, "frame count")
    for x in initial:
        scalar(x)
    pair = Pair(mod, initial, count)
    total, answers = 0, []
    for frame in frames:
        edits, requests = frame
        require(type(frame) is tuple and type(edits) is dict and
                type(requests) is tuple and len(requests) <= 256, "frame layout")
        total += len(requests)
        answers.append(pair.page(edits, requests))
    require(1800 <= total <= 20000 and pair.reached <= 80000, "work bounds")
    pair.finish()
    raw = json.dumps((name, initial, count, frames, answers), ensure_ascii=False,
                     separators=(",", ":")).encode("utf-8")
    print(mod.__name__, seed, total, pair.reached, sha256(raw).hexdigest())
    return case


def alternate(mod, first, second):
    # Interleave two independent engines with unseen combinations of initial
    # values, edits and requests. Keep querying after the other engine dies.
    a, count, _, left = first
    b, _, _, right = second
    x, y = Pair(mod, a, count), Pair(mod, b, count)
    for (e, r), (f, s) in zip(left, right, strict=True):
        x.page(f, r[::-1])
        y.page(e, s[:32] * 2)
    for hi in range(count, 0, -223):
        ids = tuple(range(hi - 1, max(-1, hi - 224), -1))
        x.page({}, ids)
        y.page({}, ids[::-1])
    x.finish()
    y.page({}, (count - 1, 0, count - 1))
    y.finish()


def examples():
    a = Pair(one, ((None,) * 16 + (255,)) * 640, 15360)
    a.page({0: "A", 8: "B"}, (23, 15, 7), ("A\nB", "B", "A"))
    a.page({7: ""}, (23,), (None,))
    a.page({16: 0, 7: None, 6: "C"}, (), ())
    a.page({13: "", 0: None}, (23, 7), (None, "C"))
    a.page({16: 128}, (23, 23, 15), ("C", "C", ""))
    a.finish()

    b = Pair(two, ((1,) * 8 + (0,) * 8 + (255,)) * 512 + (None,) * 64 + (255,), 8704)
    b.page({8704: 0, 8705: 19}, (9, 8, 0), (0, 255, 1))
    b.page({0: 5, 8: 6}, (0, 9, 8), (0, 19, 254))
    b.page({8768: 0, 8705: None, 8706: 11, 16: 4}, (), ())
    b.page({8: 0}, (9, 0), (None, 0))
    b.page({8768: 255}, (0, 8, 9, 26), (5, 4, 11, 0))
    b.finish()

    c = Pair(three, (None,) * 8191 + (2,) * 4096, 8191)
    c.page({}, (8190,), (8192,))
    c.page({8191: None}, (8190,), (None,))
    c.page({8192: 7}, (), ())
    c.page({8191: 3}, (8190, 4096), (8198, 10))
    c.page({4096: 0}, (8190,), (8188,))
    c.page({0: 4, 8191: 8, 8192: None}, (), ())
    c.page({4096: None}, (8190,), (None,))
    c.page({1: 6}, (8190, 0, 1), (8198, 4, 6))
    c.finish()


if __name__ == "__main__":
    examples()
    for module in (one, two, three):
        alternate(module, stream(module, 1), stream(module, 2))
    print("OK")
