"""Synthetic checks for order, exact values, reuse, and failure paths."""

import sys

from candidate import run


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected operation")


def example():
    events = []

    def extension(name):
        events.append(("read", name))
        return name.rsplit(".", 1)[1]

    def label(ext):
        events.append(("label", ext))
        return ext.upper()

    items = ("a.pdf", "b.pdf", "a.pdf", "c.svg", "d.pdf")
    out = run(extension, label, items)
    assert type(out) is tuple and all(type(x) is str for x in out)
    assert out == ("PDF", "PDF", "PDF", "SVG", "PDF")
    assert events == [
        ("read", "a.pdf"), ("label", "pdf"), ("read", "b.pdf"),
        ("read", "c.svg"), ("label", "svg"), ("read", "d.pdf"),
    ]
    assert run(extension, str.lower, items) == ("pdf", "pdf", "pdf", "svg", "pdf")
    assert out[0] == "PDF"


def workload(items, transform, n_prepare, n_finish):
    reads, writes = [], []

    def prepare(x):
        reads.append(x)
        return transform(x)

    def finish(x):
        writes.append(x)
        return None if x == 0 else x * 3

    actual = run(prepare, finish, items)
    expected = tuple(None if x == 0 else x * 3 for x in map(transform, items))
    assert type(actual) is tuple and actual == expected
    assert all(type(x) is type(y) for x, y in zip(actual, expected))
    assert (len(reads), len(writes)) == (n_prepare, n_finish)


def scale():
    rows = tuple(range(16384))
    workload(rows, int, len(rows), len(rows))
    workload((0,) * len(rows), int, 1, 1)
    workload(rows, lambda x: x % 23, len(rows), 23)
    workload(rows, lambda x: x // 8, len(rows), len(rows) // 8)

    # Hit a nonconsecutive pair before each growth boundary, then overflow.
    keys = [0, 1, 0]
    start = 2
    for power in range(6, 13):
        end = 1 << power
        keys.extend(range(start, end))
        keys.extend((0, 1))
        start = end
    keys.extend((4096, 0, 0, 4096))
    sequence = tuple(keys)
    workload(sequence, int, 4098, 4098)
    workload(tuple(range(len(keys))), sequence.__getitem__, len(keys), 4098)

    modulus = sys.hash_info.modulus
    collisions = tuple(i * modulus for i in range(-20, 21))
    assert len(set(map(hash, collisions))) == 1
    workload(collisions * 6, int, 41, 41)
    workload(rows, lambda i: collisions[i % 41], len(rows), 41)


class TrapType(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=TrapType):
    __slots__ = ()
    __hash__ = __repr__ = __str__ = __bytes__ = __int__ = forbidden
    __eq__ = __ne__ = __bool__ = __iter__ = __getattribute__ = forbidden


class Unhashable(Opaque):
    __slots__ = ()
    __hash__ = None


class Number(Opaque, int):
    __slots__ = ()


class Text(Opaque, str):
    __slots__ = ()


class Blob(Opaque, bytes):
    __slots__ = ()


def hostile():
    other = (True, 1.0, 1+0j, None, Number(1), Text("x"), Blob(b"x"),
             Opaque(), Unhashable(), (Opaque(),))
    for first in (1, "x", b"x"):
        # Text and bytes with the same spelling can collide under -bb.
        baseline = (first, 1, "x", b"x")
        values = (other + baseline) * 10
        protected = []

        def echo(x):
            t = type(x)
            if t is not int and t is not str and t is not bytes:
                protected.append(x)
            return x

        for prepare, items, count in (
            (echo, values, 2), (values.__getitem__, tuple(range(len(values))), 1)
        ):
            protected.clear()
            actual = run(prepare, echo, items)
            assert type(actual) is tuple and len(actual) == len(values)
            for a, b in zip(actual, values):
                t = type(b)
                assert type(a) is t
                if t is str or t is bytes or t is int:
                    assert a == b
                else:
                    assert a is b
            assert len(protected) == count * len(other) * 10

    # A cached answer may itself be completely opaque.
    token = Unhashable()
    result = run(int, lambda x: token, (3, 3, 7, 3))
    assert len(result) == 4 and all(x is token for x in result)


def failures():
    for n, fail_at in ((1, 0), (8, 5), (120, 98)):
        for stage in ("prepare", "finish"):
            for err in (KeyError("from callback"), StopIteration(5), ValueError()):
                events = []

                def record(where, i):
                    events.append((where, i))
                    if where == stage and i == fail_at:
                        raise err
                    return i

                try:
                    run(lambda i: record("prepare", i),
                        lambda i: record("finish", i), tuple(range(n)))
                except Exception as caught:
                    if type(err) is StopIteration:
                        assert type(caught) is RuntimeError and caught.__cause__ is err
                    else:
                        assert caught is err
                else:
                    raise AssertionError("swallowed callback error")
                expected = [(op, i) for i in range(fail_at)
                            for op in ("prepare", "finish")]
                expected.append(("prepare", fail_at))
                if stage == "finish":
                    expected.append(("finish", fail_at))
                assert events == expected

    # A finish failure on a fresh key after the input cache has retired.
    prepared, finished = [], []
    problem = KeyError("missing label")

    def project(i):
        prepared.append(i)
        return i % 2 if i < 90 else i

    def render(i):
        finished.append(i)
        if i == 90:
            raise problem
        return i

    try:
        run(project, render, tuple(range(128)))
    except KeyError as exc:
        assert exc is problem
    else:
        raise AssertionError("treated the callback error as a cache miss")
    assert prepared == list(range(91)) and finished == [0, 1, 90]


if __name__ == "__main__":
    empty = run(forbidden, forbidden, ())
    assert type(empty) is tuple and not empty
    single = run(int, bool, ("0",))
    assert type(single) is tuple and len(single) == 1 and single[0] is False
    example()
    scale()
    hostile()
    failures()
    print("OK")
