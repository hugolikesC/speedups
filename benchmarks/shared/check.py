"""Exact-work examples and differential tests for the shared piece store."""
from collections import Counter
from operator import add
from pathlib import Path
from random import Random
import sys
from weakref import ref

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shared import Store, Stats


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def reject(exception, fn, *args):
    try:
        fn(*args)
    except exception:
        return
    raise AssertionError(f"expected {exception.__name__}")


def order(doc, items):
    need(len(doc) == len(items) and tuple(doc) == tuple(items), "piece order")

    def shape(node):
        if node.height == 1:
            need(node.size == 1 and type(node.data) is bytes, "leaf")
            return
        a, b = node.left, node.right
        need(abs(a.height - b.height) <= 1, "balance")
        need(node.height == 1 + max(a.height, b.height), "height")
        need(node.size == a.size + b.size, "size")
        shape(a)
        shape(b)

    if items:
        shape(doc._root)
        need(doc._root.height <= 2 * len(items).bit_length(), "tree depth")
    else:
        need(doc._root is None, "empty root")


def work():
    counts = Counter()

    def parse(data):
        counts["parse"] += 1
        return int.from_bytes(data, "big")

    def total(a, b):
        counts["sum"] += 1
        return a + b

    def concatenate(a, b):
        counts["ordered"] += 1
        return a + b

    store = Store()
    p = store.map("parse@1", parse)
    as_tuple = store.map("singleton@1", lambda x: (x,), p)
    a = store.reduce("total@1", p, total, 0)
    b = store.reduce("list@1", as_tuple, concatenate, ())
    initial = list(range(4096))
    items = initial.copy()
    doc = store.document(i.to_bytes(4, "big") for i in items)

    def check(label, parses, merges):
        expected = sum(items), tuple(items), sum(items)
        need(doc.results(a, b, a) == expected, label)
        need((counts["parse"], counts["sum"], counts["ordered"]) ==
             (parses, merges, merges), label + " work")
        print(label, parses, "parses,", merges, "merges per reducer")
        counts.clear()

    check("cold", 4096, 4095)
    check("unchanged", 0, 0)
    twin = store.document(bytes(bytearray(x)) for x in doc)
    fork = doc.fork()
    previous = twin.results(b)
    need(previous == fork.results(b) and not counts, "shared document roots")
    doc.replace(92, 93, [b"\x02\x00"])
    items[92] = 512
    check("point", 1, 12)
    doc.move(1024, 2048, 3072)
    items = items[:1024] + items[2048:] + items[1024:2048]
    check("aligned move", 0, 3)
    doc.replace(0, len(doc), tuple(doc))
    doc.replace(1, 1, ())
    check("empty and equal edits", 0, 0)
    store.clear()
    need(store.stats == Stats(0, 0, 0, 0), "reset")
    need(twin.results(b) == previous == (tuple(initial),), "older documents and replies")


def differential(seed, capacity):
    rng = Random(seed)
    store = Store(capacity)
    modulus = 1000003

    def combine(first, second):
        a, b = first
        c, d = second
        return c * a % modulus, (c * b + d) % modulus

    raw = store.map("row@1", lambda x: (x,))
    code = store.map("code@1", lambda r: (len(r[0]) + 1, sum(r[0])), raw)
    sequence = store.reduce("rows@1", raw, add, ())
    affine = store.reduce("compose@1", code, combine, (1, 0))
    items = [[], [b"", b"\x00\xff"]]
    docs = [store.document(r) for r in items]
    saved = []
    palette = [rng.randbytes(i) for i in range(24)]

    for step in range(400):
        i = step % 2
        doc, rows = docs[i], items[i]
        n = len(rows)
        a = rng.randrange(n + 1)
        b = rng.randrange(a, n + 1)
        if step % 7 < 3:
            dest = rng.randrange(n - (b-a) + 1)
            doc.move(a, b, dest)
            part = rows[a:b]
            del rows[a:b]
            rows[dest:dest] = part
        else:
            new = rng.choices(palette, k=rng.randrange(13))
            if step % 37 == 0:
                a, b, new = 0, n, []
            doc.replace(a, b, iter(new))
            rows[a:b] = new
        if step % 51 == 0:
            store.clear()
        order(doc, rows)
        # Recover affine coefficients from two independent point evaluations.
        x, y = 0, 1
        for piece in rows:
            x = ((1 + len(piece)) * x + sum(piece)) % modulus
            y = ((1 + len(piece)) * y + sum(piece)) % modulus
        expected = ((y-x) % modulus, x)
        got = doc.results(affine, sequence, affine)
        need(got == (expected, tuple(rows), expected), "affine composition")
        need(doc.results(sequence) == (tuple(rows),), "single result")
        need(store.stats.entries <= capacity, "capacity")
        if step % 11 == 0:
            saved.append((got, (expected, tuple(rows), expected)))
    need(all(a == b for a, b in saved), "saved results")


def boundaries():
    store = Store()
    for n in range(8):
        original = [bytes([i]) for i in range(n)]
        for start in range(n + 1):
            for stop in range(start, n + 1):
                part = original[start:stop]
                rest = original[:start] + original[stop:]
                for dest in range(len(rest) + 1):
                    doc = store.document(original)
                    doc.move(start, stop, dest)
                    order(doc, rest[:dest] + part + rest[dest:])
    doc = store.document([])
    for i in range(2048):
        doc.replace(0, 0, [bytes([i % 256])])
    order(doc, [bytes([i % 256]) for i in reversed(range(2048))])
    it = iter(doc)
    doc.replace(0, 2048, [])
    need(len(tuple(it)) == 2048 and len(doc) == 0, "iteration snapshot")


def eviction():
    calls = []

    def null(x):
        calls.append(x)
        return None

    store = Store(2)
    stage = store.map("null@1", null)
    q = store.reduce("last@1", stage, lambda x, y: y, None)
    docs = [store.document([bytes([v])]) for v in b"abc"]
    for i in (0, 1, 0, 2, 0, 1):
        need(docs[i].results(q) == (None,), "None result")
    need(calls == [b"a", b"b", b"c", b"b"] and store.stats == Stats(2, 4, 2, 2), "LRU")
    calls.clear()
    store = Store(0)
    stage = store.map("null@1", null)
    a = store.reduce("a@1", stage, lambda x, y: None, None)
    b = store.reduce("b@1", stage, lambda x, y: None, None)
    doc = store.document([b"", b"x", b"x", b""])
    need(doc.results(a, b) == (None, None), "zero capacity")
    need(calls == list(doc) and store.stats.entries == 0, "fused map")


def validation():
    class Child(bytes):
        pass

    for n in (-1, 2.0, True):
        reject(ValueError, Store, n)
    s = Store()
    p = s.map("length@1", len)
    q = s.reduce("sum@1", p, add, 0)
    doc = s.document([b"a", b"b"])
    reject(ValueError, s.map, p.name, len)
    reject(ValueError, s.map, "", len)
    reject(TypeError, s.map, "bad", object())
    reject(ValueError, s.map, "bad", len, q)
    reject(ValueError, Store().reduce, "foreign", p, add, 0)
    reject(ValueError, Store().document([]).results, q)
    reject(ValueError, doc.results, p)
    reject(IndexError, doc.move, 0, 1, 2)
    reject(IndexError, doc.replace, 1, 0, [])
    reject(TypeError, doc.replace, True, 1, [])
    reject(TypeError, doc.replace, 0, 1, [b"ok", Child(b"x")])
    reject(TypeError, doc.replace, 1, 1, b"a")

    def interrupted():
        yield b"staged"
        doc.move(0, 1, 1)

    reject(RuntimeError, doc.replace, 0, 2, interrupted())
    order(doc, [b"a", b"b"])
    reentrant = s.reduce("recursive", s.map("call", lambda _: doc.results(q)), add, 0)
    reject(RuntimeError, doc.results, reentrant)
    need(doc.results() == () and doc.results(q) == (2,), "failure recovery")

    def parse(data):
        if data == b"b":
            raise StopIteration("bad row")
        return len(data)

    retry = s.reduce("retry", s.map("parse", parse), add, 0)
    reject(StopIteration, doc.results, q, retry)
    doc.replace(1, 2, [b"ok"])
    need(doc.results(retry, q) == (3, 3), "retry after edit")


def chain():
    # The operation chain is iterative even when the tree has just one leaf.
    s = Store(3)
    tail = s.map("size", len)
    for i in range(1200):
        tail = s.map(str(i), lambda x: x + 1, tail)
    total = s.reduce("total", tail, add, 0)
    doc = s.document()
    doc.replace(0, 0, [b"x", b""])
    need(doc.results(total) == (2401,), "long map chain")
    doc.replace(0, 2)
    need(doc.results(total) == (0,), "delete default")


def lifetime():
    class Box:
        __hash__ = None

        def __init__(self, data):
            self.data = data

        def forbidden(self, *args):
            raise AssertionError("opaque answer inspected")

        __bool__ = __eq__ = __iter__ = forbidden

    class Wrap:
        __hash__ = None

        def __call__(self, x):
            return Box(x)

    s = Store()
    p = s.map("wrap@1", Wrap())
    q = s.reduce("concat@1", p, lambda a, b: Box(a.data + b.data), Box(b""))
    doc = s.document([b"x", b"", b"y"])
    need(doc.results(q)[0].data == b"xy", "opaque result")
    reply = ref(doc.results(q)[0])
    need(reply() is not None, "premature cache release")
    s.clear()
    if sys.implementation.name == "cpython":
        need(reply() is None, "cached answer survives clear")
    need(doc.results(q)[0].data == b"xy", "after clear")
    refs = [ref(x) for x in (p, q, doc._root, doc._root.left)]
    del p, q
    if sys.implementation.name == "cpython":
        need(all(r() is None for r in refs[:2]), "operation retained")
    # Registering the same text after release gets a fresh, non-aliasing identity.
    q = s.reduce("concat@1", s.map("wrap@1", len), add, 0)
    need(doc.results(q) == (2,), "stale operation")
    doc.replace(0, 3, ())
    if sys.implementation.name == "cpython":
        need(all(r() is None for r in refs) and not s._trees.pairs and not s._trees.leaves,
             "cached key retained an old tree")
    need(doc.results(q) == (0,), "empty reduction")


if __name__ == "__main__":
    work()
    boundaries()
    for seed in (1, 2):
        for capacity in (0, 1, 7, 2048):
            differential(seed, capacity)
    eviction()
    validation()
    chain()
    lifetime()
    print("Differential, lifetime, error and boundary checks passed.")
