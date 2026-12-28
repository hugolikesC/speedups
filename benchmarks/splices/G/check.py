"""Self-test the editable bytes audit, its algebra and its generated edits."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random
import weakref


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def splice(doc, start, stop, data):
    return doc[:start] + data + doc[stop:]


class Rescan:
    """A correct control whose merge argument can die immediately."""

    def __init__(self, initial, scan, merge):
        self.doc, self.scan = initial, scan

    def value(self):
        return self.scan(self.doc)

    def replace(self, start, stop, data):
        self.doc = splice(self.doc, start, stop, data)
        return self.value()


class Regroup:
    """An independent control using irregular cuts and three parenthesizations."""

    def __init__(self, initial, scan, merge):
        self.doc = bytearray(initial)
        self.scan, self.merge = scan, merge
        self.turn = 0
        self.root = self.fold()

    def value(self):
        return self.root

    def replace(self, start, stop, data):
        self.doc[start:stop] = data
        self.turn += 1
        self.root = self.fold()
        return self.root

    def fold(self):
        widths = (1, 16, 1023, 7, 8193, 48, 511, 4096, 17)
        chunks = [self.scan(b"")]
        start, step = 0, self.turn
        while start < len(self.doc):
            stop = start + widths[step % len(widths)]
            chunks.append(self.scan(bytes(self.doc[start:stop])))
            start, step = stop, step+1
        chunks.append(self.scan(b""))
        if self.turn % 3 == 0:
            result = chunks[0]
            for part in chunks[1:]:
                result = self.merge(result, part)
            return result
        if self.turn % 3 == 1:
            result = chunks[-1]
            for part in reversed(chunks[:-1]):
                result = self.merge(part, result)
            return result
        while len(chunks) > 1:
            chunks = [self.merge(chunks[i], chunks[i+1]) if i+1 < len(chunks)
                      else chunks[i] for i in range(0, len(chunks), 2)]
        return chunks[0]


def laws(a):
    chunks = (b"", b"\0", b"\xff", b"\0\xff\0", b"\x80\0"*9,
              b"\0"*49, bytes(range(97)), bytes(range(255, -1, -1)))
    samples = chunks + (Random(1).randbytes(259), Random(2).randbytes(513))
    for raw, join, options in (
        (a._stripes, a._join_stripes, {}),
        (a._runs, a._join_runs, {"watch_hash": True}),
        (a._mirror, a._join_mirror, {"opaque": False}),
    ):
        run = a._Run(Rescan)
        domain = a._Domain(run.events, raw, join, **options)
        scan, merge = domain.callbacks()
        for value in (scan, merge) + ((scan(b"A"),) if raw is not a._mirror else ()):
            try:
                hash(value)
            except TypeError:
                run.events.clear()
            else:
                raise AssertionError("fixture should be unhashable")
        for data in samples:
            want = scan(data)
            for i in range(len(data)+1):
                run.match("cut", merge(scan(data[:i]), scan(data[i:])), want)
        for x, y, z in product(chunks, repeat=3):
            left, mid, right = scan(x), scan(y), scan(z)
            want = scan(x+y+z)
            run.match("left fold", merge(merge(left, mid), right), want)
            run.match("right fold", merge(left, merge(mid, right)), want)
        require(raw(b"\x00\xff") != raw(b"\xff\x00"), "order sensitivity")
    require(a._runs(b"") == () and a._runs(b"\0"*99) is None, "zero run sentinel")
    require(a._runs(b"\0\xff\0") == (0, 0, 1, 255, 1, 1), "seam counts")
    require(a._stripes(b"") is None and a._stripes(b"\0\xff\0") ==
            (3, b"\0\xff\0", b"\0\xff\0", 1, (0, 255) + (0,)*15), "columns")
    require(a._mirror(b"abc") == b"cba", "mirror")


def trace(base, stream, count, total):
    edits, docs = list(stream), [base]
    for start, stop, data in edits:
        require(0 <= start <= stop <= len(docs[-1]), "invalid edit")
        require(type(data) is bytes and len(data) <= 524288, "invalid payload")
        docs.append(splice(docs[-1], start, stop, data))
    require(len(edits) == count and sum(map(len, docs)) == total, "trace size")
    require(max(map(len, docs)) <= 524288, "document too large")
    return edits, docs


def traces(a):
    half = b"\0"*127 + bytes(range(256))*15 + b"\0"*128
    x, y = half+b"A"+half, half+b"BCD"+half
    cuts = {b"": {0}, x: {0, len(x)}, y: {0, len(y)}}
    for first, last in product((x, y), repeat=2):
        cuts[first+last] = {0, len(first), len(first+last)}
    edits, docs = trace(b"", a._tour(), 128, 1769477)
    seen = set()
    for old, (i, j, data), new in zip(docs, edits[:97], docs[1:]):
        require(i in cuts[old] and j in cuts[old] and data in cuts and new in cuts, "token cut")
        seen.add((old, i, j, data))
    require(len(seen) == 49+36+12 and docs[97] == b"", "complete token circuit")
    require(all(doc == x+y for doc in docs[98::2]), "inverse byte edits")
    swaps = {(u, v) for u, v in zip(docs, docs[1:]) if len(u) == len(v) and u != v}
    require(swaps == {(x+y, y+x), (y+x, x+y)} and a._stripes(x+y) != a._stripes(y+x),
            "equal-length order changes")
    _, docs = trace(b"", a._resize(), 111, 1703891)
    sizes = list(map(len, docs))
    for k in range(3, 18):
        n = 1 << k
        require(sizes.count(n) == 3 and n-1 in sizes and n+1 in sizes, "power of two")
    require(sizes[-1] == 0 and max(sizes) == 131073, "shrink to empty")
    _, docs = trace(b"", a._zeros(), 103, 1614637)
    require(a._runs(docs[3]) == (0, 255, 1, 255, 1, 0) and a._runs(docs[4]) is None,
            "nonempty zero summary")
    require(all(d == bytes(16384) for d in docs[6::6]) and docs[-1] == b"", "zero restoration")
    base = bytes(range(256))*64 + b"\x80"
    for seed in (1, 2):
        edits, docs = trace(base, a._patches(base, seed), 128, 1637690)
        for fn in (a._stripes, a._mirror):
            require(docs[1] != base and fn(docs[1]) == fn(base), "hidden swap")
            require(fn(docs[2]) != fn(base[:-96]), "swap exposed")
        require(all(d == base for d in docs[4:65:2]) and len(docs[65]) == 524288, "regrowth")
        require({e[:2] for e in edits[66:122:2]} ==
                {(i, j) for i in range(7) for j in range(i, 7)}, "all six-byte cuts")
        require(all(d == docs[66] for d in docs[66:123:2]), "tiny inverses")


def broken(**methods):
    return type("Fault", (Rescan,), methods)


def faults(a):
    yield broken(value=lambda s: s.doc), "tour value after 0 wrong summary"
    yield broken(value=lambda s: None), "zero value after 0 wrong summary"
    yield broken(value=lambda s: s.scan(bytearray(s.doc))), "scan needs plain bytes"
    yield broken(value=lambda s: s.scan(s.doc.replace(b"\0", b""))), "tour replace 1"
    low = bytes(i & 127 for i in range(256))
    yield broken(value=lambda s: s.scan(s.doc.translate(low))), "tour replace 1"

    class Backward(Rescan):
        def __init__(self, initial, scan, merge):
            super().__init__(initial, scan, merge)
            self.merge = merge

        def value(self):
            return self.merge(self.scan(self.doc[1:]), self.scan(self.doc[:1]))

    class SkipNone(Backward):
        def value(self):
            left, right = self.scan(self.doc[:-1]), self.scan(self.doc[-1:])
            if left is None:
                return right
            if right is None:
                return left
            return self.merge(left, right)

    class RawPiece(Backward):
        def value(self):
            return self.merge(self.scan(self.doc), b"")

    yield Backward, "tour replace 1"
    yield SkipNone, "zero replace 3"
    yield RawPiece, "invalid merge argument"

    def stale(s, i, j, data):
        old = s.value()
        Rescan.replace(s, i, j, data)
        return old

    def same_size(s, i, j, data):
        if j-i == len(data):
            return s.value()
        return Rescan.replace(s, i, j, data)

    def drop_delete(s, i, j, data):
        return Rescan.replace(s, i, j, data) if data else s.value()

    yield broken(replace=stale), "tour replace 1"
    yield broken(replace=same_size), "resize replace 6"
    yield broken(replace=drop_delete), "zero replace 3"
    yield broken(replace=lambda s, i, j, d: Rescan.replace(s, i, j+1, d)), "zero replace 2"
    yield broken(replace=lambda s, i, j, d: Rescan.replace(s, i, i+len(d), d)), "zero replace 2"
    yield broken(replace=lambda s, i, j, d: Rescan.replace(s, i & 65535, j & 65535, d)), "resize replace 61"

    class Deferred(Rescan):
        pending = None

        def replace(self, i, j, data):
            self.pending = splice(self.doc, i, j, data)
            return self.scan(self.pending)

        def value(self):
            if self.pending is not None:
                self.doc, self.pending = self.pending, None
            return super().value()

    yield Deferred, "resize replace 6"

    class ColdShortcut(Rescan):
        cold = True

        def value(self):
            self.cold = False
            return super().value()

        def replace(self, i, j, data):
            # Incorrectly abandon the first edit if its summary matches the
            # unmaterialized initial state. The next deletion exposes the loss.
            if self.cold:
                candidate = self.scan(splice(self.doc, i, j, data))
                if candidate == self.value():
                    return candidate
            return super().replace(i, j, data)

    yield ColdShortcut, "mirror replace 2"

    class Once(Rescan):
        seen = False

        def value(self):
            if self.seen:
                return None
            self.seen = True
            return super().value()

    yield Once, "zero value after 0"

    cache = {}

    def shared(s):
        if s.doc not in cache:
            cache[s.doc] = s.scan(s.doc)
        return cache[s.doc]

    yield broken(value=shared), "zero value after 0"

    engines = []

    def singleton(*args):
        if not engines:
            engines.append(Rescan(*args))
        return engines[0]

    yield singleton, "zero value after 0"

    owners = []

    def reuse(initial, scan, merge):
        for prior, engine in owners:
            if prior is scan:
                return engine
        engine = Rescan(initial, scan, merge)
        owners.append((scan, engine))
        return engine

    yield reuse, "resize replace 1"

    shared_reply = []

    class SharedReply(Rescan):
        def value(self):
            return shared_reply[0] if shared_reply else super().value()

        def replace(self, i, j, data):
            self.doc = splice(self.doc, i, j, data)
            shared_reply[:] = [self.scan(self.doc)]
            return shared_reply[0]

    yield SharedReply, "tour value after 1 wrong summary"

    def require_hash(initial, scan, merge):
        cache = {scan: merge}
        return Rescan(initial, scan, cache[scan])

    yield require_hash, "tour make raised TypeError"

    def probing(op):
        def value(s):
            summary = s.scan(s.doc)
            try:
                op(summary)
            except (TypeError, AttributeError):
                pass
            return summary
        return broken(value=value)

    def write(x):
        x.flag = 1

    for op, why in (
        (bool, "truth test"), (len, "length"), (repr, "formatting"), (iter, "iteration"),
        (hash, "hash"), (lambda x: x == x, "comparison"), (lambda x: x[0], "index"),
        (lambda x: x+x, "arithmetic"), (lambda x: x.copy(), "attribute access"),
        (write, "mutation"),
    ):
        yield probing(op), "forbidden operation: " + why

    class Weak:
        def __init__(self, initial, scan, merge):
            self.doc, self.ref = initial, weakref.ref(scan)

        def value(self):
            return self.ref()(self.doc)

        def replace(self, i, j, data):
            self.doc = splice(self.doc, i, j, data)
            return self.value()

    if a._immediate():
        yield Weak, "tour replace 1 [0,0) with 16386 bytes raised TypeError"
        held = []

        def leak(*args):
            engine = Rescan(*args)
            held.append(engine)
            return engine

        yield leak, "retained a callback"


def main():
    spec = spec_from_file_location("splice_audit", Path(__file__).with_name("audit.py"))
    a = module_from_spec(spec)
    spec.loader.exec_module(a)
    laws(a)
    traces(a)
    expected = dict(engines=5, edits=598, values=613, held=1211, grew=249, shrank=249,
                    unchanged=47, scanned_bytes=8363385, peak_bytes=524288,
                    release_checks=4 if a._immediate() else 0)
    for make in (Rescan, Regroup):
        got = a.exercise(make)
        require(got == expected and all(type(v) is int for v in got.values()), "audit counts")
    rejected = 0
    for make, cause in faults(a):
        try:
            a.exercise(make)
        except AssertionError as exc:
            message = str(exc)
            if " replace " in cause and cause[-1].isdigit():
                correct = message.startswith(cause + " [") and message.endswith(" wrong summary")
            else:
                correct = cause in message
            if not correct:
                raise AssertionError(f"expected {cause!r}, got {exc!r}") from exc
            rejected += 1
        else:
            raise AssertionError(f"missed fault {cause!r}")
    require(rejected == (34 if a._immediate() else 32), "fault coverage")
    print("PASS", expected, f"per control, 2 controls, {rejected} faulty variants rejected")


if __name__ == "__main__":
    main()
