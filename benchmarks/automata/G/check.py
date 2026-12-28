"""Self-test the automata audit using independent controls and known faults."""

from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import weakref


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def splice(doc, i, j, data):
    return doc[:i] + data + doc[j:]


class Direct:
    """Use only step, starting in zero for each document."""

    def __init__(self, initial, scan, merge, step, states):
        self.doc, self.step = initial, step

    def value(self):
        return self.step(self.doc, 0)

    def replace(self, start, stop, data):
        self.doc = splice(self.doc, start, stop, data)
        return self.value()


class Grouped:
    """Use only scan and merge, with changing cuts and balanced reductions."""

    def __init__(self, initial, scan, merge, step, states):
        self.doc = bytearray(initial)
        self.scan, self.merge = scan, merge
        self.turn = 0
        self.answer = self.reduce()

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        self.doc[start:stop] = data
        self.turn += 1
        self.answer = self.reduce()
        return self.answer

    def reduce(self):
        sizes = (1, 16, 255, 1025, 64, 4095, 65537)
        pieces = [self.scan(b"")]
        i = 0
        while i < len(self.doc):
            j = i + sizes[(self.turn + len(pieces)) % len(sizes)]
            pieces.append(self.scan(bytes(self.doc[i:j])))
            i = j
        pieces.append(self.scan(b""))
        while len(pieces) > 1:
            pieces = [self.merge(pieces[j], pieces[j+1]) if j+1 < len(pieces)
                      else pieces[j] for j in range(0, len(pieces), 2)]
        return pieces[0][0]


class Singletons:
    """Reconstruct the table from public answers and discard all callbacks."""

    def __init__(self, initial, scan, merge, step, states):
        self.doc = initial
        self.columns = tuple(scan(bytes([b])) for b in range(256))
        self.weights = tuple(col[0][1] for col in self.columns) if states == 1 else None
        self.answer = self.walk()

    def walk(self):
        if self.weights is not None:
            return 0, sum(map(self.weights.__getitem__, self.doc))
        t = score = 0
        for b in self.doc:
            t, w = self.columns[b][t]
            score += w
        return t, score

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        self.doc = splice(self.doc, start, stop, data)
        self.answer = self.walk()
        return self.answer


def slow(tables, data, start):
    s, w = start, 0
    for b in data:
        w += tables[1][s][b]
        s = tables[0][s][b]
    return s, w


def check_tables(a):
    visited = 0
    for n in range(1, 17):
        tables = a._balanced(n)
        word = a._circuit(tables[0])
        seen = set()
        state = score = 0
        for b in word:
            seen.add((state, b))
            score += tables[1][state][b]
            state = tables[0][state][b]
        require(len(word) == 256*n and seen == {(s, b) for s in range(n) for b in range(256)},
                "Euler coverage")
        require((state, score) == (0, -128*n), "Euler answer")
        visited += len(seen)
        for pair in (tables, a._random_tables(n, 1), a._random_tables(n, 2)):
            for rows, lo, hi in ((pair[0], 0, n-1), (pair[1], -2**31, 2**31-1)):
                require(type(rows) is tuple and len(rows) == n, "row count")
                for row in rows:
                    require(type(row) is tuple and len(row) == 256 and
                            all(type(x) is int and lo <= x <= hi for x in row), "table cells")
            events = []
            scan, merge, step = a._callbacks(pair, events)
            for f in (scan, merge, step):
                try:
                    hash(f)
                except TypeError:
                    pass
                else:
                    raise AssertionError("callback must be unhashable")
            identity = tuple((s, 0) for s in range(n))
            require(scan(b"") == identity, "empty identity")
            require(tuple(step(b"", s) for s in range(n)) == identity, "empty start states")
            for b in range(256):
                expected = tuple((pair[0][s][b], pair[1][s][b]) for s in range(n))
                require(scan(bytes([b])) == expected, "one-byte transition")
            data = b"\xff\0" + word[:33] + b"\x80\0\xff"
            expected = tuple(slow(pair, data, s) for s in range(n))
            require(scan(data) == expected, "scan answers")
            require(tuple(step(data, s) for s in range(n)) == expected, "individual steps")
            for i in range(len(data)+1):
                left, right = scan(data[:i]), scan(data[i:])
                require(merge(left, right) == expected, "split law")
            x, y, z = scan(data[:7]), scan(data[7:19]), scan(data[19:])
            require(merge(merge(x, y), z) == merge(x, merge(y, z)) == expected, "associativity")
            require(merge(identity, expected) == merge(expected, identity) == expected,
                    "independently built summaries")
            require(not events, "valid calls flagged")
    require(visited == 34816, "total transition coverage")

    # Compose summaries of virtual repeated bytes to the exact length limit.
    # Only the fixture callbacks are tested here. No huge engine input is made.
    pair = a._table(1, lambda s, b: (0, a.LOW if b == 128 else a.HIGH if b == 255 else 0))
    scan, merge, step = a._callbacks(pair, [])
    for b, extreme in ((128, -(1 << 63)), (255, (1 << 63) - (1 << 32))):
        out = scan(bytes([b]))
        for _ in range(32):
            out = merge(out, out)
        require(out == ((0, extreme),), "full-range score")
    scan, _, _ = a._callbacks(a._table(2, a._pulse_rule), [])
    require(scan(b"..") == scan(b"tt") and scan(b".x.") != scan(b"txt"), "hidden behavior")


def run_group(a, group, make):
    run = a._Run(make)
    group(run)
    return run.finish()


def cached(initial, scan, merge, step, states):
    # Standard decorator metadata probes can fail harmlessly on opaque objects.
    return Direct(initial, scan, merge, lru_cache(maxsize=1)(step), states)


def fault(**methods):
    return type("Fault", (Direct,), methods)


def faults(a):
    # Isolate each fault in the group intended to expose it.
    yield a._invisible, fault(value=lambda s: (False, 0)), "expected a plain state and score pair"
    yield a._invisible, fault(value=lambda s: (0, 0.0)), "expected a plain state and score pair"
    yield a._invisible, fault(value=lambda s: [0, 0]), "expected a plain state and score pair"
    yield a._all_states, fault(value=lambda s: s.step(s.doc.replace(b"\0", b""), 0)), "circuit 1 value"
    yield a._latent, fault(value=lambda s: s.step(bytes(b & 127 for b in s.doc), 0)), "dormant replace 1 "
    yield a._resets, fault(value=lambda s: s.step(s.doc, 1)), "reset value after 0"
    yield a._resets, fault(replace=lambda s, i, j, d: Direct.replace(s, i, j+1, d)), "reset replace 3 "
    yield a._wide, fault(replace=lambda s, i, j, d: Direct.replace(s, i & 65535, j & 65535, d)), "offset replace 1 "

    def wrong_stop(s, i, j, data):
        return Direct.replace(s, i, i+len(data), data)

    yield a._invisible, fault(replace=wrong_stop), "hidden replace 2 "

    def skip_delete(s, i, j, data):
        return Direct.replace(s, i, j, data) if data else s.value()

    yield a._wide, fault(replace=skip_delete), "offset replace 5 "

    class StaleRead(Direct):
        def __init__(self, *args):
            super().__init__(*args)
            self.saved = self.step(self.doc, 0)

        def value(self):
            return self.saved

        def replace(self, i, j, data):
            self.doc = splice(self.doc, i, j, data)
            return self.step(self.doc, 0)

    class Deferred(Direct):
        pending = None

        def replace(self, i, j, data):
            self.pending = splice(self.doc, i, j, data)
            return self.step(self.pending, 0)

        def value(self):
            if self.pending is not None:
                self.doc, self.pending = self.pending, None
            return super().value()

    yield a._alignment, StaleRead, "alignment value after 3"
    yield a._alignment, Deferred, "alignment replace 2 "

    def stale(s, i, j, data):
        old = s.value()
        new = Direct.replace(s, i, j, data)
        return old if old[0] == new[0] else new

    yield a._resets, fault(replace=stale), "reset replace 1 "

    def score_only(s, i, j, data):
        old = s.value()
        new = Direct.replace(s, i, j, data)
        return old if old[1] == new[1] else new

    yield a._latent, fault(replace=score_only), "dormant replace 7 "

    def same_answer(s, i, j, data):
        updated = splice(s.doc, i, j, data)
        result = s.step(updated, 0)
        if result != s.value():
            s.doc = updated
        return result

    yield a._latent, fault(replace=same_answer), "dormant replace 5 "

    class EqualMap(Direct):
        def __init__(self, initial, scan, merge, step, states):
            super().__init__(initial, scan, merge, step, states)
            self.scan = scan

        def replace(self, i, j, data):
            if self.scan(self.doc[i:j]) != self.scan(data):
                self.doc = splice(self.doc, i, j, data)
            return self.value()

    yield a._invisible, EqualMap, "hidden replace 2 "

    def absolute(s, i, j, data):
        updated = splice(s.doc, i, j, data)
        cut = min(i+64, len(s.doc), len(updated))
        reuse = s.step(s.doc[:cut], 0) == s.step(updated[:cut], 0)
        old = s.value()
        s.doc = updated
        return old if reuse else s.value()

    yield a._alignment, fault(replace=absolute), "alignment replace 1 "

    class Split(Direct):
        def __init__(self, initial, scan, merge, step, states):
            super().__init__(initial, scan, merge, step, states)
            self.scan, self.merge = scan, merge

        def value(self):
            left, right = self.scan(self.doc[:1]), self.scan(self.doc[1:])
            dest, score = left[0]
            return right[dest][0], score + right[0][1]

    class Backward(Split):
        def value(self):
            return self.merge(self.scan(self.doc[1:]), self.scan(self.doc[:1]))[0]

    yield a._resets, Split, "reset value after 0"
    yield a._resets, Backward, "reset value after 0"

    def narrow(s):
        state, cost = Direct.value(s)
        return state, (cost + 2**31) % 2**32 - 2**31

    def rounded(s):
        state, cost = Direct.value(s)
        return state, int(float(cost))

    yield a._wide, fault(value=narrow), "offset value after 0"
    yield a._precision, fault(value=rounded), "precision replace 1 "

    def float_join(s, i, j, data):
        s.doc = splice(s.doc, i, j, data)
        if not i:
            return s.value()
        t, x = s.step(s.doc[:i], 0)
        u, y = s.step(s.doc[i:], t)
        return u, int(float(x) + float(y))

    yield a._precision, fault(replace=float_join), "precision replace 2 "

    def powers(initial, scan, merge, step, states):
        if states & (states-1):
            raise ValueError
        return Direct(initial, scan, merge, step, states)

    yield a._all_states, powers, "circuit 3 make raised ValueError"

    def nonempty(initial, scan, merge, step, states):
        if states > 1 and not initial:
            raise ValueError
        return Direct(initial, scan, merge, step, states)

    yield a._interleaved, nonempty, "third 7 make raised ValueError"

    def use_hash(initial, scan, merge, step, states):
        lookup = {step: states}
        return Direct(initial, scan, merge, step, lookup[step])

    yield a._alignment, use_hash, "alignment make raised TypeError"

    cache = {}

    def by_size(initial, scan, merge, step, states):
        if states not in cache:
            cache[states] = step
        return Direct(initial, scan, merge, cache[states], states)

    yield a._interleaved, by_size, "second 1 value after 0"

    instances = []

    def singleton(initial, scan, merge, step, states):
        for other, obj in instances:
            if step is other:
                return obj
        obj = Direct(initial, scan, merge, step, states)
        instances.append((step, obj))
        return obj

    yield a._interleaved, singleton, "third 1 replace 1 "

    def probing(op):
        def value(s):
            try:
                op(s)
            except (AttributeError, TypeError):
                pass
            return Direct.value(s)
        return fault(value=value)

    for op, reason in (
        (lambda s: s.step(s.doc, state=0), "callback arguments"),
        (lambda s: s.step(bytearray(s.doc), 0), "step needs bytes"),
        (lambda s: s.step(s.doc, True), "invalid start state"),
        (lambda s: s.step(s.doc, 2), "invalid start state"),
        (lambda s: s.step.transitions, "callback inspection"),
    ):
        yield a._alignment, probing(op), reason

    class BadMerge(Split):
        def value(self):
            return self.merge((), self.scan(self.doc))[0]

    class BadScan(Split):
        def value(self):
            return self.scan(memoryview(self.doc))[0]

    yield a._alignment, BadMerge, "invalid merge summary"
    yield a._alignment, BadScan, "scan needs bytes"

    if a._immediate():
        held = []

        def leak(*args):
            obj = Direct(*args)
            held.append(obj)
            return obj

        class Weak(Direct):
            def __init__(self, initial, scan, merge, step, states):
                self.doc, self.ref = initial, weakref.ref(step)

            def value(self):
                return self.ref()(self.doc, 0)

        yield a._alignment, leak, "retained a callback"
        yield a._alignment, Weak, "alignment replace 1 [0,0) with 1 bytes raised TypeError"


def main():
    spec = spec_from_file_location("automata_audit", Path(__file__).with_name("audit.py"))
    a = module_from_spec(spec)
    spec.loader.exec_module(a)
    check_tables(a)
    counts = dict(engines=31, state_counts=16, edits=853, values=844, replies=1697,
                  oracle_bytes=10936806, peak_bytes=4194306,
                  release_checks=28 if a._immediate() else 0)
    for engine in (Direct, Grouped, Singletons):
        seen = a.exercise(engine)
        require(seen == counts and all(type(v) is int for v in seen.values()), "inconsistent counts")
    run_group(a, a._interleaved, cached)
    detected = 0
    for group, make, cause in faults(a):
        try:
            run_group(a, group, make)
        except AssertionError as exc:
            msg = str(exc)
            correct = cause in msg
            if (" replace " in cause or " value" in cause) and "raised" not in cause:
                correct = msg.startswith(cause) and " expected " in msg and ", got " in msg
            if not correct:
                raise AssertionError(f"expected {cause!r}, got {exc!r}") from exc
            detected += 1
        else:
            raise AssertionError(f"missed fault {cause!r}")
    require(detected == (36 if a._immediate() else 34), "negative controls missing")
    print("PASS", counts, f"per control, 3 full controls, {detected} faults caught")


if __name__ == "__main__":
    main()
