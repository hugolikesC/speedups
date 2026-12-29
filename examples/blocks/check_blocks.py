"""No-clock functional checks for the adjacent speedups_blocks.py on Python 3.10+."""
from itertools import product
from pathlib import Path
from random import Random
import sys

if not __debug__:
    raise SystemExit("run without -O")
sys.path.insert(0, str(Path(__file__).resolve().parent))
before = set(sys.modules)
from speedups_blocks import map_stages
assert set(sys.modules) - before == {"speedups_blocks"}


def forbidden(*args):
    raise AssertionError("unexpected operation")


class Trap(type):
    __eq__ = __hash__ = forbidden


class Opaque(metaclass=Trap):
    __eq__ = __hash__ = __bool__ = __repr__ = forbidden


class Number(int):
    __eq__ = __hash__ = forbidden


class Text(str):
    __eq__ = __hash__ = forbidden


class Binary(bytes):
    __eq__ = __hash__ = forbidden


class Batch(tuple):
    __len__ = __iter__ = __getitem__ = forbidden


def arguments():
    for args in ((None, int, ()), (int, None, ()), (int, int, []), (int, int, Batch())):
        try:
            map_stages(*args)
        except TypeError:
            continue
        raise AssertionError("bad arguments accepted")
    assert map_stages(prepare=forbidden, finish=forbidden, items=()) == ()
    assert map_stages(int, lambda x: map_stages(abs, str, (x, -x)), (1, 1)) == (("1", "1"),)*2


def examples():
    rng = Random(2375971)
    binary = lambda x: str(x).encode()
    for n in (0, 1, 2, 3, 8, 9, 64, 129, 256, 4095, 4096, 4097, 8193):
        for make in (int, str, binary):
            for k in (7, 128, max(1, n)):
                ids = list(range(n))
                rng.shuffle(ids)
                rows = tuple(make(i % k) for i in ids)
                yield int, abs, rows
                yield lambda x: int(x) % 7, str, rows
    for k in (1, 2, 127, 128, 129, 256, 4095, 4096, 4097):
        cycle = tuple(i % k for i in range(8193))
        yield int, str, cycle
        yield cycle.__getitem__, int, tuple(range(len(cycle)))
    p = sys.hash_info.modulus
    keys = (-1, -2, 2**5010, *range(-19*p, 20*p, p))
    yield abs, lambda x: x % 7, keys * 100
    keys = ("x",) * 4096 + (b"x",) * 4096 + ("x",)
    yield keys.__getitem__, type, tuple(range(len(keys)))
    atoms = (0, True, -0.0, 0.0, "x", b"x", Number(0), Text("x"), Binary(b"x"), Opaque())
    for values in product(atoms, repeat=2):
        for row in (values, values * 11):
            yield lambda x: x, lambda x: x, row
            yield row.__getitem__, lambda x: x, tuple(range(len(row)))
    for prefix in ("x", b"x", 1):
        yield lambda x: x, lambda x: x, (prefix,) * 4000 + atoms * 32
    targets = (Opaque(), None, False, 0, (), NotImplemented, Ellipsis)
    yield lambda x: x % len(targets), targets.__getitem__, tuple(range(5000))


def differential():
    jobs = positions = 0
    for prepare, finish, items in examples():
        expected = tuple(map(finish, map(prepare, items)))
        answer = map_stages(prepare, finish, items)
        assert type(answer) is tuple
        for a, b in zip(answer, expected, strict=True):
            if a is not b:
                t = type(a)
                assert t is type(b) and (t is str or t is bytes or t is int) and a == b
        jobs += 1
        positions += len(items)
    return jobs, positions


def reuse():
    values = tuple(range(128))*64
    for _ in range(2):
        raw, labels = [], []

        def prepare(x):
            raw.append(x)
            return x // 16

        assert map_stages(prepare, labels.append, values) == (None,) * 8192
        assert raw == list(range(128))*2 and labels == list(range(8))
    assert map_stages(abs, str, values) == tuple(map(str, values))

    # Preserve an early repeat so the intermediate table fills and then rolls over.
    mixed = (0, 0) + tuple(range(1, 4096)) + (0, 4096, 0, 1)
    seen = []
    items = tuple(range(len(mixed)))
    assert map_stages(mixed.__getitem__, seen.append, items) == (None,) * len(items)
    assert seen == list(range(4097)) + [0, 1]


def failures():
    class End(StopIteration):
        pass

    cases = [((0,), 0), ((0, 1), 1), ((0,)*20, 0), ((0, 1, 0, 2, 3)*20, 2)]
    cases += [(tuple(range(n+2)), n) for n in (3, 128, 129, 4095, 4096, 4097)]
    count = 0
    for stage, exc, (rows, bad), boxed in product(
            ("p", "f"), (KeyError, KeyboardInterrupt, StopIteration, End), cases, (False, True)):
        problem = exc("test")
        trace = []

        def visit(phase, x):
            trace.append((phase, x))
            if phase == stage and x == bad:
                raise problem

        def prepare(x):
            visit("p", x)
            return (x,) if boxed else x

        def finish(mid):
            x = mid[0] if boxed else mid
            visit("f", x)
            return x

        try:
            map_stages(prepare, finish, rows)
        except BaseException as error:
            if isinstance(problem, StopIteration):
                assert type(error) is RuntimeError and error.__cause__ is problem
            else:
                assert error is problem
        else:
            raise AssertionError("callback failure suppressed")
        expected = [(op, i) for i in range(bad) for op in ("p", "f")] + [("p", bad)]
        if stage == "f":
            expected.append(("f", bad))
        assert trace == expected
        assert map_stages(int, int, rows) == rows
        count += 1
    return count


if __name__ == "__main__":
    arguments()
    jobs, positions = differential()
    reuse()
    print("Passed", jobs, "jobs,", positions, "positions and", failures(), "failure traces")
