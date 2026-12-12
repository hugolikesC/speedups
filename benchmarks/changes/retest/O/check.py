"""Untraced answer, counter and object lifetime checks for audit.py."""

from collections import OrderedDict
import sys

if __package__:
    from .audit import LARGE, scenarios, target
else:
    from audit import LARGE, scenarios, target


class Replay:
    """Compare the live API to full recomputation on a separate state."""

    def __init__(self, cls, callback, entries, edges):
        self.data = {}
        self.fn = callback
        self.model = cls(callback, {}, max_entries=entries, max_edges=edges)

    def compare(self, requests, results):
        expected = [self.fn(key, self.data.get) for key in requests]
        assert type(results) is list and expected == results
        assert all(type(x) is type(y) for x, y in zip(expected, results))

    def __call__(self, requests):
        self.compare(requests, self.model(requests))

    def update(self, edits):
        self.model.update(edits)
        for key, value in edits.items():
            if value is None:
                self.data.pop(key, None)
            else:
                self.data[key] = value

    def clear(self):
        self.model.clear()

    def stream(self, frames):
        rows = list(frames)
        it = self.model.stream(iter(rows))
        for edits, requests in rows:
            assert edits == {}
            results = next(it)
            self.compare(requests, results)
            yield results
        assert next(it, None) is None


def replay(cls):
    # Public counters in order, followed by live entries and links.
    limited = (0, 8192, 0, 8160, 0, 32, 32)
    replacements = (0, 5, 0, 1, 0, 4, 0)
    uncached_pair = (0, 2, 0, 0, 2, 0, 0)
    expected = {
        "turnover": limited,
        "entries-only": limited,
        "edges-only": limited,
        "all-fit": (0, 8192, 0, 0, 0, 8192, 8192),
        "cycle": (0,) * 7,
        "burst": (0,) * 7,
        "fanout": (0, 4096, 4096, 0, 0, 0, 0),
        "small": replacements,
        "large": replacements,
        "bypass": (0, 5, 0, 0, 5, 0, 0),
        "stored": (0, 1, 0, 0, 0, 0, 0),
        "missing-1": (1, 1, 0, 0, 0, 1, 1),
        "missing-32": (1, 1, 0, 0, 0, 1, 32),
        "missing-33": uncached_pair,
        "missing-1024": uncached_pair,
        "aliases": (0, 2, 1, 0, 0, 1, 1),
        "long-id": (0, 2, 0, 1, 0, 1, 0),
        "disabled": uncached_pair,
        "stream": uncached_pair,
    }
    for name, entries, edges, fn, actions in scenarios():
        case = Replay(cls, fn, entries, edges)
        for _ in actions(case):
            stats = case.model.stats
            assert 0 <= stats.entries <= entries and 0 <= stats.edges <= edges
        assert case.model.stats == expected.pop(name), name
        case.clear()
        assert case.model.stats == stats[:5] + (0, 0)
    assert not expected


def overflow(cls):
    # An uncacheable request must finish and leave a fitting neighbour intact.
    def fn(key, read):
        if key == "wide":
            for i in range(1000):
                read(str(i))
            return read("tail")
        return read("field")

    model = cls(fn, {"tail": b"end"}, max_entries=1, max_edges=1)
    assert model(["a", "wide", "a"]) == [None, b"end", None]
    assert model.stats == (1, 2, 0, 0, 1, 1, 1)
    assert model.update({"field": 0}) == 1
    assert model(["a"]) == [0]
    assert model.update({"field": None}) == 1
    assert model(["a"]) == [None]


def references(cls):
    # Prebuild two separate objects and watch them through partial retirement.
    first, second = "x" * LARGE, "x" * LARGE
    assert first == second and first is not second

    def fn(request, read):
        if request == "first":
            read("local")
            return read(first)
        return read(second)

    model = cls(fn, {}, max_entries=2, max_edges=3)
    a, b = sys.getrefcount(first), sys.getrefcount(second)

    def extra():
        return sys.getrefcount(first) - a, sys.getrefcount(second) - b

    assert model(["first", "second"]) == [None, None]
    both = extra()
    assert model.update({"local": 1}) == 1
    assert model.stats.entries == model.stats.edges == 1
    survivor = extra()
    model.clear()
    assert extra() == (0, 0)
    print("Extra references to equal names with two users, one user, then clear",
          both, survivor, extra())


def payload_refs(cls):
    payload = bytes(LARGE)
    model = cls(lambda _, read: read("data"), {}, max_entries=1, max_edges=1)
    baseline = sys.getrefcount(payload)
    model.update({"data": payload})
    assert model(["label"]) == [payload]
    cached = sys.getrefcount(payload) - baseline
    model.clear()
    stored = sys.getrefcount(payload) - baseline
    model.update({"data": None})
    assert sys.getrefcount(payload) == baseline
    print("Extra payload references after lookup, clear and deletion", cached, stored, 0)


def suspended(cls):
    request = "r" * LARGE

    def frame(_):
        return {}, [request]

    model = cls(lambda key, read: True, {}, max_entries=0, max_edges=0)
    it = model.stream(map(frame, range(1)))
    baseline = sys.getrefcount(request)
    assert next(it) == [True]
    paused = sys.getrefcount(request) - baseline
    model.clear()
    cleared = sys.getrefcount(request) - baseline
    it.close()
    assert sys.getrefcount(request) == baseline
    print("Extra request references after yield, clear and close", paused, cleared, 0)


def capacities():
    print("Size of one long ASCII name", sys.getsizeof("r" * LARGE))
    # Match the two insertion and removal histories with plain containers.
    data = {f"spot-{i:06d}": 1 for i in range(8192)}
    for i in range(8192):
        del data[f"spot-{i:06d}"]
    print("Emptied state dict above fresh bytes", sys.getsizeof(data) - sys.getsizeof({}))

    answers, users = OrderedDict(), {"inventory": None}
    for i in range(4096):
        key = f"rack-{i:06d}"
        answers[key] = users["hold/" + key] = None
    for i in reversed(range(4096)):
        key = f"rack-{i:06d}"
        del answers[key], users["hold/" + key]
    del users["inventory"]
    print("Emptied OrderedDict and reverse dict above fresh bytes",
          sys.getsizeof(answers) - sys.getsizeof(OrderedDict()),
          sys.getsizeof(users) - sys.getsizeof({}))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    cls = target()
    replay(cls)
    overflow(cls)
    references(cls)
    payload_refs(cls)
    suspended(cls)
    capacities()
    print("All checks passed")
