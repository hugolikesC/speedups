"""Audit complete export histories and a threshold for two distant edits."""

import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def records(raw):
    return raw.removesuffix(b"\n").split(b"\n") if raw else ()


def parse(op, row):
    if op == "search":
        start = row.index(b" ")
        words = dict.fromkeys(w.lower() for w in row[start + 1:].split())
        return row[:start], tuple(sorted(words))
    values = [int(w) for w in row.split()]
    if op == "orders":
        item, n, price, rate = values
        gross = n * price
        saved, rem = divmod(gross * rate, 10000)
        if rem >= 5000:
            saved += 1
        return item, gross, saved, gross - saved
    pairs = [(values[j], values[j + 1]) for j in range(1, len(values), 2)]
    x, y = zip(*pairs)
    return values[0], min(x), min(y), max(x), max(y)


def reference(payload):
    op, views = payload
    return tuple(tuple(parse(op, row) for row in records(view)) for view in views)


def verify(actual, expected, context, path=()):
    if type(actual) is not type(expected):
        raise AssertionError((context, path, type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError((context, path, len(actual), len(expected)))
        for i, (x, y) in enumerate(zip(actual, expected)):
            verify(x, y, context, path + (i,))
    elif actual != expected:
        raise AssertionError((context, path, actual, expected))


def small(op, a, b):
    # Every triple over all ordered lists of at most two rows. Both rows
    # have the same ending, so a reverse match may start inside a key.
    lists = [b"\n".join(p) for size in range(3) for p in product((a, b), repeat=size)]
    for i, (x, y, z) in enumerate(product(lists, repeat=3)):
        versions = (x, y, z, z, x, y)
        yield f"{op}-triple-{i}", (op, tuple(
            raw + b"\n" if raw and j % 2 else raw for j, raw in enumerate(versions)))


def fixtures():
    for op, a, b in (("orders", b"9 1 1 5000", b"89 1 1 5000"),
                     ("geometry", b"9 -3 2", b"89 -3 2"),
                     ("search", b"x Fir fIR", b"ax Fir fIR")):
        yield f"{op}-empty", (op, ())
        yield from small(op, a, b)
    big = (1 << 255) - 1
    line = f"{big} 1 {1 << 238} 10000".encode()
    for op, rows in (
        ("orders", (line, b"0\t1 1 4999", b"3 1 1 5000", b"4 0 99 10000",
                    b"4 11 37 0", b"5 001 350 625")),
        ("geometry", (f"3 {-big} {big}".encode(), b"4 0 -30 9 100 8 -90",
                      b"3 3 3 2 2 4 4", b"33\t0 0", b"5 -4 -5", b"3 3 3")),
        ("search", (b"k  pine\tPIne Fir", b"K  Fir  pine", b"K \t ",
                    b"x " + b"leaf " * 85 + b"x", b"x " + b"leaf " * 85 + b"y",
                    b"ax leaf y"))):
        a, b, c, d, e, f = rows
        order = ((a, b), (a, b, c), (b, c, d), (c, d, e), (d, e, f),
                 (b, a, e, c), (a, e, c, c), (c, a, e, c), (), (e,), (e, e, f))
        views = tuple(b"\n".join(v) + (b"\n" if v and j % 2 else b"")
                      for j, v in enumerate(order))
        yield f"{op}-breaks", (op, views + views[::-1])


def row(index, version, padding):
    # Forty-eight different words. The changing rows end in a different
    # digit each time, so the trailing match trims to the last whole row.
    start = 48 * index + (version if index in (1, 14) else 0)
    text = b" ".join(f"T{start + j:03}".encode() for j in range(47, -1, -1))
    key = f"k{index:02}".encode()
    width = 256 + (padding if index == 1 else 0)
    return key + b" " * (width - 1 - len(key) - len(text)) + text + b"\n"


def two_edits(padding):
    return "search", tuple(b"".join(row(i, t, extra) for i in range(16))
                           for t, extra in enumerate(padding))


def inner_example(views):
    """Test one extra exact interior comparison on the two-edit family."""
    prior = old = None
    results = []
    calls = 0
    for raw in views:
        # LF-terminated examples with one common row at either edge.
        a = raw.index(b"\n") + 1
        b = raw.index(b"\n", a) + 1
        d = raw.rindex(b"\n", 0, len(raw) - 1) + 1
        c = raw.rindex(b"\n", 0, d - 1) + 1
        if (old is not None and raw[:a] == old[:p] and raw[d:] == old[s:]
                and 0 < c - b == r - q and raw.startswith(memoryview(old)[q:r], b, c)):
            left = parse("search", raw[a:b - 1])
            right = parse("search", raw[c:d - 1])
            prior = prior[:1] + (left,) + prior[2:-2] + (right,) + prior[-1:]
            calls += 2
        else:
            prior = tuple(parse("search", part) for part in records(raw))
            calls += len(prior)
        results.append(prior)
        old, p, q, r, s = raw, a, b, c, d
    return tuple(results), calls


def object_count(answers):
    # All references stay live. Only identity matters for this diagnostic.
    return len({id(record) for result in answers for record in result})


def main(original, proposal):
    methods = load("original", original).direct, load("proposal", proposal).improved
    saved = []
    views = positions = 0

    def check(label, payload):
        nonlocal views, positions
        expected = reference(payload)
        views += len(expected)
        positions += sum(map(len, expected))
        results = []
        for method in methods:
            case = label, method.__name__
            try:
                result = method(payload)
            except Exception as error:
                raise AssertionError(case) from error
            verify(result, expected, case)
            results.append(result)
        saved.append((label, results, expected))
        return results

    for label, payload in fixtures():
        check(label, payload)
    first = None
    for label, extra in (("padding-7", (7,) * 12), ("padding-8", (8,) * 12),
                         ("moving-middle", (0, 3, 7, 8, 32, 0, 5, 11, 1, 2, 6, 7))):
        job = two_edits(extra)
        direct, improved = check(label, job)
        if first is None:
            first = improved
        else:
            verify(improved, first, (label, "space invariance"))
        alternative, calls = inner_example(job[1])
        verify(alternative, direct, (label, "interior demonstration"))
        print(label, "row positions", sum(map(len, direct)), "live row tuples",
              "direct", object_count(direct), "improved", object_count(improved),
              "interior example", object_count(alternative), "example decodes", calls)
    for label, replies, expected in saved:
        for method, reply in zip(methods, replies):
            verify(reply, expected, (label, method.__name__, "retained"))
    print("PASS", len(saved), "jobs", views, "snapshots", positions,
          "row positions per method, all saved replies rechecked")


if __name__ == "__main__":
    _, original, proposal = sys.argv
    main(original, proposal)
