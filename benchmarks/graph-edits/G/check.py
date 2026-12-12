"""Stand-alone self-test. No candidate modules or benchmark data are imported."""

from math import comb

import audit


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def legal(value):
    return (value is None or type(value) in (bytes, str)
            or (type(value) is int and -(2**63) <= value < 2**63))


def rebuild(value):
    if type(value) is str:
        return (value + "\x00")[:-1]
    if type(value) is bytes:
        return bytes(bytearray(value))
    return value


class CheckedReplay:
    """Check the fixture contract and independently evaluate a stack of goals."""

    def __init__(self, initial, nodes, targets):
        require(type(initial) is type(nodes) is type(targets) is tuple, "graph containers")
        require(all(map(legal, initial)), "input values")
        for i, node in enumerate(nodes, len(initial)):
            require(type(node) is tuple and len(node) == 2, "node shape")
            fn, parents = node
            require(callable(fn) and type(parents) is tuple, "node members")
            require(all(type(p) is int and 0 <= p < i for p in parents), "parent index")
        size = len(initial) + len(nodes)
        require(all(type(t) is int and 0 <= t < size for t in targets), "target index")
        self.state = dict(enumerate(initial))
        self.nodes = nodes
        self.targets = targets
        self.first = True
        self.previous = None

    def apply(self, edits):
        require(type(edits) is dict and (not self.first or not edits), "frame shape")
        self.first = False
        for k, v in edits.items():
            require(type(k) is int and k in self.state and legal(v), "invalid edit")
        self.state.update(edits)
        results = self.state.copy()
        m = len(results)
        # Include disconnected nodes to check their return types too.
        pending = list(range(m, m + len(self.nodes)))
        while pending:
            i = pending[-1]
            if i not in results:
                fn, parents = self.nodes[i - m]
                missing = [p for p in parents if p not in results]
                if missing:
                    pending.extend(missing)
                    continue
                results[i] = fn(*map(results.__getitem__, parents))
                require(legal(results[i]), "callback result")
            pending.pop()
        # Both equal copies and reuse of immutable outputs must be accepted.
        answer = tuple(rebuild(results[t]) for t in self.targets)
        if self.previous is not None and all(
            type(x) is type(y) and x == y for x, y in zip(answer, self.previous)
        ):
            return self.previous
        self.previous = answer
        return answer


def check_tour(initial, frames, symbols, reverse):
    def encode(x):
        for i, token in enumerate(symbols):
            if type(token) is type(x) and x == token:
                return i
        raise AssertionError("symbol outside the tour alphabet")

    n, k = len(initial), len(symbols)
    start = state = tuple(map(encode, initial))
    seen = set()
    changes = [0] * (n+1)
    for edits in frames[1:]:
        require(list(edits) == sorted(edits, reverse=reverse), "edit insertion order")
        label = tuple(encode(edits[i]) if i in edits else -1 for i in range(n))
        seen.add((state, label))
        changes[sum(state[i] != label[i] for i in edits)] += 1
        state = tuple(encode(edits[i]) if i in edits else state[i] for i in range(n))
    require(state == start, "open tour")
    require(len(seen) == len(frames) - 1 == (k * (k+1))**n, "missing or repeated edge")
    expected = [k**n * comb(n, i) * (k-1)**i * 2**(n-i) for i in range(n+1)]
    require(changes == expected, "wrong number of actual input changes")


# Hand-checked traces for small graphs. The other traces use direct formulas.
_TRACES = {
    "empty": [(), ()],
    "example": [(12, 8, 8, 12), (7, 3, 2, 7), (7, 3, 2, 7)],
    "constants": [(42, b"abab", None, "ab", b"ab", None)] * 3,
    "no-targets": [()] * 4,
    "cancel": [(v,) for v in (8, 8, 9, 3, 8, 8)],
    "gate": [(v,) for v in (0, 0, 0, 19, 19, -4, 9, 9, -4, -4, -4)],
    "interior-gap": [(v,) for v in (9, 9, 12, 9)],
    "diamond": [(20, 2, 2, 20), (80, 8, 4, 80), (221, 12, 5, 221),
                (120, 12, 6, 120), (110, 11, 6, 110), (20, 2, 2, 20)],
}


def formula(name, frame, values):
    if name in _TRACES:
        return _TRACES[name][frame]
    if name == "inputs":
        return tuple(values[i] for i in (5, 4, 3, 2, 0, 1, 0, 5))
    if name == "derived-types":
        x = audit._TOKENS[values[0]]
        return x, type(x).__name__, x, x
    if name == "mixed":
        x, y = values
        same = type(x) is type(y)  # One representative of each type.
        a, b = type(x).__name__, type(y).__name__
        triple = repr((x, y, x))
        return triple, y, a if same else y, int(same), x, a, b, x, None, y, triple
    if name in ("bits", "bits-reversed"):
        a, b, c, d = values
        g = int(a != b)
        result = 2048*a + 512*(2*c+d) + 144*(2*a+b) + 64*g + 11
        if name == "bits-reversed":
            return (result,)
        return result, 2*g+d, 3*g+d, d, 11, result, a, 2*g+d, 2*b+a
    if name == "deep":
        a, b = values
        result = 8515*(1-a) + 131*b
        return result, 1-a, a, b, result
    if name == "wide":
        diff = [values[0] - v for v in values[1:]]
        result = sum(i*x for i, x in enumerate(diff, 1)) + 258*diff[0] + 259*diff[-1]
        return result, values[1], values[0], result, values[257], *reversed(diff)
    if name == "ring":
        def at(depth, offset):
            return sum(comb(depth, i) * values[(offset+i) % 17] for i in range(depth+1)) % 8
        return (*(at(18, 5*i) for i in range(17)), at(8, 3), at(18, 0))
    raise AssertionError(f"no independent formula for {name}")


def fixtures():
    names = set()
    count = 0
    for name, initial, nodes, targets, frames in audit._cases():
        require(name not in names, "duplicate name")
        names.add(name)
        require(type(frames) is list and frames and not frames[0], "missing first frame")
        if name in ("bits", "bits-reversed", "deep", "mixed"):
            symbols = (None, 0, "", b"") if name == "mixed" else (0, 1)
            check_tour(initial, frames, symbols, name == "bits-reversed")
        if name in _TRACES:
            require(len(frames) == len(_TRACES[name]), name)
        state = list(initial)
        subject = audit.reference(initial, nodes, targets)
        for i, edits in enumerate(frames):
            for k, v in edits.items():
                state[k] = v
            expected = formula(name, i, state)
            actual = subject.apply(edits)
            require(len(expected) == len(actual) and all(
                type(x) is type(y) and x == y for x, y in zip(expected, actual)
            ), f"reference {name} frame {i}")
        count += len(frames)
    require(len(names) == 16 and count == 3191, "unexpected fixture inventory")
    return count


def altered(hook):
    class Faulty:
        def __init__(self, *graph):
            self.source = audit.reference(*graph)

        def apply(self, edits):
            return hook(self.source, edits)

    return Faulty


def mutate(source, edits):
    result = source.apply(edits)
    edits.clear()
    return result


def late_mutation(source, edits):
    if hasattr(source, "old"):
        source.old.clear()
    source.old = edits
    return source.apply(edits)


def late_read(source, edits):
    if hasattr(source, "old"):
        source.apply(source.old)
    source.old = edits
    return source.apply(edits)


class LiveView(tuple):
    """Incorrect output whose iterator follows the latest frame."""

    def __new__(cls, source):
        view = super().__new__(cls, source.latest)
        view.source = source
        return view

    def __iter__(self):
        return iter(self.source.latest)


def unstable(source, edits):
    source.latest = source.apply(edits)
    return LiveView(source)


def rollback(source, edits):
    saved = source.inputs.copy()
    result = source.apply(edits)
    if hasattr(source, "prev") and all(
        type(x) is type(y) and x == y for x, y in zip(result, source.prev)
    ):
        source.inputs = saved
    source.prev = result
    return result


def wrap_counter(source, edits):
    source.tick = (getattr(source, "tick", -1) + 1) % 1024
    if source.tick == 0 and hasattr(source, "first"):
        return ()
    source.first = True
    return source.apply(edits)


def faults():
    shared = []

    def singleton(*graph):
        if not shared:
            shared.append(audit.reference(*graph))
        return shared[0]

    def probe_callbacks(probe):
        def make(initial, nodes, targets):
            for fn, _ in nodes:
                probe(fn)
            return audit.reference(initial, nodes, targets)
        return make

    def change_callback(initial, nodes, targets):
        for fn, _ in nodes:
            if isinstance(fn, audit._Pair):
                fn.scale = 4
        return audit.reference(initial, nodes, targets)

    def drop_parents(initial, nodes, targets):
        nodes = tuple((fn, tuple(dict.fromkeys(parents))) for fn, parents in nodes)
        return audit.reference(initial, nodes, targets)

    yield singleton, "right frame 1 slot 0"
    yield probe_callbacks(hash), "left factory raised TypeError"
    yield probe_callbacks(lambda f: f == f), "left factory raised TypeError"
    yield change_callback, "left changed a callback parameter"
    yield drop_parents, "constants frame 0 apply raised TypeError"
    yield altered(mutate), "left frame 1 caller's edits changed"
    yield altered(late_mutation), "retained example frame 1 caller's edits changed"
    yield altered(late_read), "left frame 2 slot 0"
    yield altered(unstable), "retained left frame 0 slot 0"
    yield altered(rollback), "cancel frame 2 slot 0"
    yield altered(wrap_counter), "bits frame 1024 expected 9 targets"
    yield altered(lambda r, e: list(r.apply(e))), "left frame 0 expected tuple"
    yield altered(lambda r, e: r.apply(e)[::-1]), "left frame 0 slot 1"
    yield altered(lambda r, e: r.apply(e)[:-1]), "left frame 0 expected 5 targets"
    yield altered(lambda r, e: r.apply(dict(list(e.items())[:1]))), "left frame 1 slot 0"
    yield altered(lambda r, e: r.apply({k: v for k, v in e.items() if v is not None})), (
        "inputs frame 2 slot 2"
    )
    yield altered(lambda r, e: tuple(False if type(x) is int and x == 0 else x
                                    for x in r.apply(e))), (
        "left frame 3 slot 2 expected int 0, got bool False"
    )
    yield altered(lambda r, e: tuple(x.decode() if type(x) is bytes else x for x in r.apply(e))), (
        "constants frame 0 slot 1 expected bytes"
    )


def main():
    count = fixtures() + 16  # Two interleaved instances, eight calls each.
    for make in (CheckedReplay, audit.reference):
        require(audit.exercise(make) == count, "wrong number of checked frames")
    caught = 0
    for factory, diagnostic in faults():
        try:
            audit.exercise(factory)
        except AssertionError as exc:
            require(diagnostic in str(exc), f"wanted {diagnostic!r}, got {exc!r}")
            caught += 1
        else:
            raise AssertionError(f"undetected fault, wanted {diagnostic}")
    require(caught == 18, "unexpected fault inventory")
    print(f"OK | {count} frames per factory | 2 correct replays | {caught} faults detected")


if __name__ == "__main__":
    main()
